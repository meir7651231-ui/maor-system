"""מנהל 773 (מבקר 287ℹ️, BACKLOG): הודעת העצירה אחרי שחזור אמרה «בדקו ביומן היוצאים לפני שמאשרים שוב» — אבל
יומן היוצאים של גבי שוחזר מאותו גיבוי ואין בו מה שיצא אחריו. בעל העסק בודק, לא מוצא, מאשר ⇒ שליחה כפולה ללקוח.
עכשיו: ההודעה אומרת שהיומן של גבי שוחזר, ומפנה ליומן ההודעות של ספק ה-SMS/המייל.
"""
from __future__ import annotations

from app.backup import create_backup, restore_backup
from app.db import DB
from app.secretbox import SecretBox, generate_key
from app.service import CollectService

DANA = ("972501234567", "c1@example.com")


def _backup_restore(svc, clock, tmp_path):
    box = SecretBox.from_spec(f"k1:{generate_key()}")
    create_backup(svc.db.conn, tmp_path / "n.gbk", box)
    dest = restore_backup(tmp_path / "n.gbk", tmp_path / "r.db", box)
    return CollectService(svc.s, DB(str(dest)), gi=svc.gi, clock=clock)


def _alert(s2) -> str:
    return s2.db.one("SELECT body FROM messages WHERE intent='restore_hold' AND needs_owner=1")["body"]


def test_alert_sends_owner_to_provider_log_not_gabi_outbox(svc, clock, tmp_path):
    svc.sync()
    svc.approve(svc.plan()[0], confirm_open=True)
    alert = _alert(_backup_restore(svc, clock, tmp_path))
    assert "חזרו לאישור" in alert
    assert "ספק ה-SMS/המייל" in alert
    assert "היומן של גבי שוחזר" in alert
    assert "יומן היוצאים" not in alert


def test_restored_outbox_really_lacks_the_post_backup_send(svc, clock, tmp_path):
    """הסיבה לשינוי, כעובדה: מה שיצא אחרי הגיבוי לא נמצא ביומן המשוחזר."""
    svc.sync()
    rid = svc.plan()[0]
    svc.approve(rid, confirm_open=True)
    box = SecretBox.from_spec(f"k1:{generate_key()}")
    create_backup(svc.db.conn, tmp_path / "n.gbk", box)
    svc.dispatch()                                                     # יוצא אחרי הגיבוי
    assert [m for m in svc.sender.sent if m["to"] in DANA]
    n_live = svc.db.one("SELECT COUNT(*) AS n FROM messages WHERE direction='out'")["n"]
    assert n_live > 0
    dest = restore_backup(tmp_path / "n.gbk", tmp_path / "r.db", box)
    s2 = CollectService(svc.s, DB(str(dest)), gi=svc.gi, clock=clock)
    assert s2.db.one("SELECT COUNT(*) AS n FROM messages WHERE direction='out'")["n"] == 0
    assert s2.db.one("SELECT status FROM reminders WHERE id=?", (rid,))["status"] == "pending_approval"
    assert "ספק ה-SMS/המייל" in _alert(s2)


def test_nothing_queued_no_provider_sentence(svc, clock, tmp_path):
    svc.sync()
    alert = _alert(_backup_restore(svc, clock, tmp_path))
    assert "חזרו לאישור" not in alert and "היומן של גבי שוחזר" not in alert
