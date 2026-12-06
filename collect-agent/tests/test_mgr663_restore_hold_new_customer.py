"""מנהל 663 (מבקר 431 · QQQQQQQ 🟠): לקוחה שנוצרה **אחרי הגיבוי** וכתבה «אני במצוקה» ⇒ אחרי השחזור הסנכרון יצר
אותה מחדש בלי השהיה ובלי כרטיס «בדקו», ו-plan() בנה לה תזכורת — היומן הוחל רק על לקוחות שקיימים ב-DB המשוחזר.
עכשיו: מצב היומן ללקוח שאין לו שורה נשמר ב-`restore_hold_pending` (גיבוב + קטגוריה בלבד) ומוחל פעם אחת כשהסנכרון
יוצר אותו (`pending_hold_apply`, רק לפי external_id)."""
from __future__ import annotations

from dataclasses import replace
from datetime import timedelta
from pathlib import Path

from app import restore_guard
from app.backup import create_backup, restore_backup
from app.db import DB
from app.secretbox import SecretBox, generate_key
from app.service import CollectService
from tests.conftest import gi_doc

MICHAL = "053-1111111"
CARD = restore_guard.RESTORED_HOLD_CARD


def _setup(svc, fake_gi, tmp_path):
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat(),
                    optout_ledger=str(tmp_path / "optout.ledger"))
    box = SecretBox.from_spec(f"k1:{generate_key()}")
    svc.sync()
    bk = create_backup(svc.db.conn, tmp_path / "b.gbk", box)
    fake_gi.docs.append(gi_doc(5, amount="300.00", phone=MICHAL, name="מיכל"))
    svc.sync()
    return box, bk


def _restore(svc, clock, tmp_path, box, bk):
    s2 = CollectService(svc.s, DB(str(restore_backup(bk, tmp_path / "r.db", box, ledger=svc.s.optout_ledger))),
                        gi=svc.gi, clock=clock)
    restore_guard.release(s2.db, actor="owner", note="בדקתי הסרות", at=clock().isoformat())
    return s2


def _michal(s):
    return s.db.one("SELECT id, paused_reason, disputed, legal_hold FROM customers WHERE external_id='cl5'")


def _active_reminders(s, cid):
    return s.db.q("SELECT r.id FROM reminders r JOIN invoices i ON i.id=r.invoice_id WHERE i.customer_id=? "
                  "AND r.status NOT IN ('cancelled','rejected')", (cid,))


def _pending(s):
    if not s.db.one("SELECT 1 FROM sqlite_master WHERE type='table' AND name='restore_hold_pending'"):
        return 0
    return s.db.one("SELECT COUNT(*) n FROM restore_hold_pending")["n"]


def test_pending_stored_on_restore_then_applied_once_on_sync(svc, fake_gi, clock, tmp_path):
    box, bk = _setup(svc, fake_gi, tmp_path)
    svc.inbound("sms", MICHAL, "אני במצוקה")
    s2 = _restore(svc, clock, tmp_path, box, bk)
    assert _pending(s2) == 1 and _michal(s2) is None
    s2.sync()
    c = _michal(s2)
    assert (c["paused_reason"] or "").startswith("distress")
    assert _pending(s2) == 0
    cards = s2.db.q("SELECT customer_id, body FROM messages WHERE intent=?", (CARD,))
    assert [r["customer_id"] for r in cards] == [c["id"]] and "אני במצוקה" not in cards[0]["body"]
    assert s2.db.one("SELECT 1 FROM audit WHERE action='restore_hold_pending_applied'")
    clock.now += timedelta(days=3)
    s2.sync()
    s2.plan()
    assert not _active_reminders(s2, c["id"])
    assert len(s2.db.q("SELECT 1 FROM messages WHERE intent=?", (CARD,))) == 1   # נצרך פעם אחת


def test_dispute_after_backup_restored_for_new_customer(svc, fake_gi, clock, tmp_path):
    box, bk = _setup(svc, fake_gi, tmp_path)
    cid = _michal(svc)["id"]
    svc.db.x("UPDATE customers SET disputed=1 WHERE id=?", (cid,))
    svc._ledger_hold(cid, "owner", disputed=True)
    s2 = _restore(svc, clock, tmp_path, box, bk)
    s2.sync()
    assert _michal(s2)["disputed"] == 1


def test_legal_hold_after_backup_restored_for_new_customer(svc, fake_gi, clock, tmp_path):
    box, bk = _setup(svc, fake_gi, tmp_path)
    svc.set_legal_hold(_michal(svc)["id"], "תיק פתוח אצל עו״ד כהן 2026/12")
    s2 = _restore(svc, clock, tmp_path, box, bk)
    s2.sync()
    assert _michal(s2)["legal_hold"] == restore_guard.LEGAL_RESTORED


def test_released_before_restore_nothing_pending(svc, fake_gi, clock, tmp_path):
    box, bk = _setup(svc, fake_gi, tmp_path)
    svc.inbound("sms", MICHAL, "אני במצוקה")
    svc.resume_customer(_michal(svc)["id"])
    s2 = _restore(svc, clock, tmp_path, box, bk)
    assert _pending(s2) == 0
    s2.sync()
    assert not _michal(s2)["paused_reason"]
    assert not s2.db.q("SELECT 1 FROM messages WHERE intent=?", (CARD,))


def test_other_new_customer_not_affected(svc, fake_gi, clock, tmp_path):
    box, bk = _setup(svc, fake_gi, tmp_path)
    svc.inbound("sms", MICHAL, "אני במצוקה")
    s2 = _restore(svc, clock, tmp_path, box, bk)
    fake_gi.docs.append(gi_doc(6, amount="200.00", phone="053-2222222", name="רונית"))
    s2.sync()
    r = s2.db.one("SELECT paused_reason, disputed FROM customers WHERE external_id='cl6'")
    assert not r["paused_reason"] and not r["disputed"]


def test_source_guard_pending_by_external_id_only():
    src = Path(restore_guard.__file__).read_text(encoding="utf-8")
    body = src.split("def pending_hold_apply", 1)[1].split("\ndef ", 1)[0]
    assert "customer_key(external_id, 0)" in body and "if not external_id" in body
