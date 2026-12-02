"""מנהל 579 (מבקר 372🟡 NNNN): «שולם» ידני וביטולו נרשמים ביומן השלילות (מחוץ ל-DB) ומוחלים בשחזור מגיבוי.

היה: סימון «שולם» אחרי הגיבוי נעלם בשחזור ⇒ החשבונית «פתוחה» ⇒ תזכורת גבייה על חשבונית ששולמה.
"""
from __future__ import annotations

import json
from dataclasses import replace
from datetime import timedelta

from app import restore_guard
from app.backup import create_backup, restore_backup
from app.db import DB
from app.secretbox import SecretBox, generate_key
from app.service import CollectService


def _iid(s, num="1001"):
    return s.db.one("SELECT id FROM invoices WHERE number=?", (num,))["id"]


def _restore(svc, clock, tmp_path, before, after):
    box = SecretBox.from_spec(f"k1:{generate_key()}")
    led = tmp_path / "optout.ledger"
    svc.s = replace(svc.s, optout_ledger=str(led))
    svc.sync()
    before(svc)
    bk = create_backup(svc.db.conn, tmp_path / "b.gbk", box)
    after(svc)
    s2 = CollectService(svc.s, DB(str(restore_backup(bk, tmp_path / "r.db", box, ledger=str(led)))), gi=svc.gi,
                        clock=clock)
    return s2


def _noop(s):
    return None


def _hold_msg(s2):
    return s2.db.one("SELECT body FROM messages WHERE intent=? ORDER BY id DESC LIMIT 1",
                     (restore_guard.HOLD_INTENT,))["body"]


def test_mark_after_backup_restored_and_reported(svc, clock, tmp_path):
    s2 = _restore(svc, clock, tmp_path, _noop, lambda s: s.mark_paid_outside(_iid(s)))
    inv = s2.db.one("SELECT status, owner_paid_at FROM invoices WHERE number='1001'")
    assert inv["status"] == "closed" and inv["owner_paid_at"]
    assert "1 חשבוניות נסגרו שוב" in _hold_msg(s2)
    a = s2.db.one("SELECT detail FROM audit WHERE action='restore_paid_marks'")
    assert json.loads(a["detail"]) == {"paid_marks": 1, "paid_unmarks": 0, "paid_pending": 0}
    # אחרי השחזור הסימון ניתן לביטול כרגיל (owner_paid_at נשמר)
    assert s2.reopen_invoice(_iid(s2))["status"] == "open"


def test_unmark_after_backup_reopens(svc, clock, tmp_path):
    """סימון לפני הגיבוי + ביטול אחריו ⇒ השחזור לא מחזיר «שולם» שבוטל (חוב שנעלם מהגבייה)."""
    s2 = _restore(svc, clock, tmp_path, lambda s: s.mark_paid_outside(_iid(s)), lambda s: s.reopen_invoice(_iid(s)))
    inv = s2.db.one("SELECT status, owner_paid_at FROM invoices WHERE number='1001'")
    assert inv["status"] == "open" and inv["owner_paid_at"] is None
    restore_guard.release(s2.db, actor="owner", note="בדקתי הסרות", at=clock().isoformat())
    clock.now += timedelta(days=1)
    s2.plan()
    assert s2.db.q("SELECT r.id FROM reminders r JOIN invoices i ON i.id=r.invoice_id WHERE i.number='1001'")


def test_mark_then_unmark_after_backup_last_state_wins(svc, clock, tmp_path):
    s2 = _restore(svc, clock, tmp_path, _noop,
                  lambda s: (s.mark_paid_outside(_iid(s)), s.reopen_invoice(_iid(s))))
    assert s2.db.one("SELECT status FROM invoices WHERE number='1001'")["status"] == "open"
    assert s2.db.one("SELECT 1 FROM audit WHERE action='restore_paid_marks'") is None


def test_ledger_holds_hash_only(svc, clock, tmp_path):
    svc.sync()
    svc.mark_paid_outside(_iid(svc))
    rows = [r for r in restore_guard.revocations_read() if r["kind"] == "inv_paid"]
    assert rows and rows[-1]["paid"] is True
    assert set(rows[-1]) == {"kind", "key", "at", "paid"} and len(rows[-1]["key"]) == 64


def test_closed_at_source_not_touched(svc, clock, tmp_path):
    """ביטול-סימון ביומן לא פותח חשבונית שבגיבוי נסגרה במקור (owner_paid_at ריק)."""
    def before(s):
        s.db.x("UPDATE invoices SET status='closed', closed_at='2026-01-01' WHERE number='1001'")
    rows = [{"kind": "inv_paid", "key": None, "paid": False}]
    s2 = _restore(svc, clock, tmp_path, before, _noop)
    k = restore_guard.invoice_key(s2.db.one("SELECT external_id FROM invoices WHERE number='1001'")["external_id"],
                                  _iid(s2))
    rows[0]["key"] = k
    assert restore_guard.paid_marks_apply(s2.db.conn, rows) == {"paid_marks": 0, "paid_unmarks": 0, "paid_pending": 0}
    assert s2.db.one("SELECT status FROM invoices WHERE number='1001'")["status"] == "closed"
