"""מנהל 580 (תקיפה עצמית של 579): «שולם» ידני על חשבונית שבזמן הגיבוי עוד לא הייתה ב-DB.

היה: paid_marks_apply עובר רק על החשבוניות שבשחזור ⇒ הסימון לא נמצא ⇒ «נבלע». הסנכרון הבא (המקור עדיין מציג את
החשבונית פתוחה — לכן סומנה ידנית) יוצר אותה מחדש «פתוחה» ⇒ תזכורת גבייה על חשבונית ששולמה. עכשיו: סימון שלא
נמצא לו יעד נשמר כ«ממתין» בשחזור ומוחל כשהסנכרון יוצר את החשבונית (רק לפי external_id — מזהה פנימי לא יציב).
"""
from __future__ import annotations

from dataclasses import replace

from app import restore_guard
from app.backup import create_backup, restore_backup
from app.db import DB
from app.secretbox import SecretBox, generate_key
from app.service import CollectService
from tests.conftest import gi_doc


def _restore(svc, clock, tmp_path, fake_gi, after):
    box = SecretBox.from_spec(f"k1:{generate_key()}")
    led = tmp_path / "optout.ledger"
    svc.s = replace(svc.s, optout_ledger=str(led))
    svc.sync()
    bk = create_backup(svc.db.conn, tmp_path / "b.gbk", box)
    fake_gi.docs.append(gi_doc(7, name="רונית אבן"))   # חשבונית חדשה במקור אחרי הגיבוי
    svc.sync()
    after(svc)
    return CollectService(svc.s, DB(str(restore_backup(bk, tmp_path / "r.db", box, ledger=str(led)))), gi=svc.gi,
                          clock=clock)


def _iid(s, num="1007"):
    return s.db.one("SELECT id FROM invoices WHERE number=?", (num,))["id"]


def _hold_msg(s2):
    return s2.db.one("SELECT body FROM messages WHERE intent=? ORDER BY id DESC LIMIT 1",
                     (restore_guard.HOLD_INTENT,))["body"]


def test_mark_on_invoice_missing_from_backup_applies_on_next_sync(svc, clock, tmp_path, fake_gi):
    s2 = _restore(svc, clock, tmp_path, fake_gi, lambda s: s.mark_paid_outside(_iid(s)))
    assert s2.db.one("SELECT 1 FROM invoices WHERE number='1007'") is None
    assert "ימתינו לסנכרון" in _hold_msg(s2)
    s2.sync()
    inv = s2.db.one("SELECT status, owner_paid_at FROM invoices WHERE number='1007'")
    assert inv["status"] == "closed" and inv["owner_paid_at"]
    restore_guard.release(s2.db, actor="owner", note="בדקתי", at=clock().isoformat())
    s2.plan()
    assert not s2.db.q("SELECT r.id FROM reminders r JOIN invoices i ON i.id=r.invoice_id "
                       "WHERE i.number='1007' AND r.status IN ('draft','approved','queued')")
    # הסימון שהוחל ניתן לביטול כרגיל, והסנכרון שאחריו לא סוגר שוב (הממתין נצרך)
    assert s2.reopen_invoice(_iid(s2))["status"] == "open"
    s2.sync()
    assert s2.db.one("SELECT status FROM invoices WHERE number='1007'")["status"] == "open"
    assert s2.db.one("SELECT 1 FROM audit WHERE action='restore_paid_mark_pending_applied'")


def test_mark_then_unmark_on_missing_invoice_leaves_it_open(svc, clock, tmp_path, fake_gi):
    def after(s):
        s.mark_paid_outside(_iid(s))
        s.reopen_invoice(_iid(s))
    s2 = _restore(svc, clock, tmp_path, fake_gi, after)
    s2.sync()
    assert s2.db.one("SELECT status FROM invoices WHERE number='1007'")["status"] == "open"


def test_pending_never_matches_internal_id(svc, clock, tmp_path, fake_gi):
    """חשבונית בלי external_id לא נכנסת לממתינים — מזהה פנימי אחרי שחזור יכול להיות חשבונית אחרת."""
    from app.restore_guard import invoice_key, paid_marks_apply
    svc.sync()
    conn = svc.db.conn
    rows = [{"kind": "inv_paid", "key": invoice_key(None, 999), "paid": True, "at": "2026-11-08T10:00:00"}]
    res = paid_marks_apply(conn, rows)
    assert res.get("paid_pending", 0) == 1   # נספר כממתין (אי אפשר לדעת מהגיבוב), אבל…
    # …הסנכרון (תמיד עם external_id) לא סוגר אף חשבונית לפיו
    svc.sync()
    assert not svc.db.q("SELECT 1 FROM invoices WHERE status='closed' AND owner_paid_at IS NOT NULL")
