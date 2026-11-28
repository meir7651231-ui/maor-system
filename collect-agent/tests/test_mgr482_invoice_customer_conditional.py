"""מנהל 482 (STATUS 477–481 «הבא» מנוע): סריקת `UPDATE invoices SET status='closed'` ו-`UPDATE customers SET
paused_reason` שקראו מצב ואז עדכנו לפי מזהה בלבד.

• רענון לפני שליחה יוצא לרשת; «שולם» של בעל העסק בינתיים ⇒ closed_at שלו נדרס ו-refresh_closed נרשם כאילו
  המערכת סגרה.
• «שולם מחוץ למערכת» משני מכשירים ⇒ audit כפול ו-closed_at נדרס.
• שחרור הבטחה שפגה (release_expired_pauses) — בעל העסק/הלקוח רשמו בינתיים מחלוקת או הבטחה חדשה ⇒ נמחקה
  ⇒ תזכורות חזרו למי שבמחלוקת.
• עצירה מהודעת לקוח (inbox) — השהיה חזקה שנרשמה בין הקריאה לעדכון נדרסה לחלשה.
"""
from __future__ import annotations

import inspect
import re

from app import inbox as inbox_mod
from app import service as service_mod


def _approved(svc):
    svc.sync()
    rid = svc.plan()[0]
    svc.approve(rid)
    return svc._reminder(rid)


def test_refresh_close_keeps_owner_paid(svc):
    r = _approved(svc)
    iid = r["invoice_id"]

    def fresh(inv):   # בעל העסק סימן «שולם» בזמן שהרענון ברשת; המקור מחזיר מסמך סגור
        svc.db.x("UPDATE invoices SET status='closed', owner_paid_at='OWNER', closed_at='OWNER' WHERE id=?", (iid,))
        return None
    svc._fresh_doc = fresh
    svc._vanish_held = lambda _iid: False
    assert svc._refresh_before_send(r) == "closed"
    row = svc._invoice(iid)
    assert (row["status"], row["closed_at"]) == ("closed", "OWNER")
    assert not svc.db.one("SELECT 1 FROM audit WHERE action='refresh_closed'")


def test_refresh_close_normal(svc):
    r = _approved(svc)
    svc._fresh_doc = lambda inv: None
    svc._vanish_held = lambda _iid: False
    assert svc._refresh_before_send(r) == "closed"
    assert svc._invoice(r["invoice_id"])["status"] == "closed"
    assert svc.db.one("SELECT 1 FROM audit WHERE action='refresh_closed'")


def test_mark_paid_outside_twice(svc):
    svc.sync()
    iid = svc.db.one("SELECT id FROM invoices WHERE status='open' ORDER BY id LIMIT 1")["id"]
    real = svc._invoice
    stale = dict(real(iid))
    svc.mark_paid_outside(iid)
    first = real(iid)["closed_at"]
    svc._invoice = lambda _i: stale          # המכשיר השני קרא לפני הסגירה
    try:
        try:
            svc.mark_paid_outside(iid)
            raise AssertionError("expected ValueError")
        except ValueError:
            pass
    finally:
        svc._invoice = real
    assert real(iid)["closed_at"] == first
    assert len(svc.db.q("SELECT 1 FROM audit WHERE action='invoice_marked_paid'")) == 1


def _promise_customer(svc, until="2020-01-01"):
    svc.sync()
    cid = svc.db.one("SELECT customer_id FROM invoices ORDER BY id LIMIT 1")["customer_id"]
    svc.db.x("UPDATE customers SET paused_reason=? WHERE id=?", (f"promise:until={until}", cid))
    return cid


def test_release_expired_does_not_clear_new_pause(svc):
    cid = _promise_customer(svc)
    real = svc.db.q

    def q(sql, args=()):
        rows = real(sql, args)
        if "paused_reason LIKE" in sql:      # מחלוקת נרשמה בין הקריאה לשחרור
            svc.db.x("UPDATE customers SET paused_reason='disputed' WHERE id=?", (cid,))
        return rows
    svc.db.q = q
    try:
        assert svc.inbox.release_expired_pauses() == 0
    finally:
        svc.db.q = real
    assert svc.db.one("SELECT paused_reason FROM customers WHERE id=?", (cid,))["paused_reason"] == "disputed"
    assert not svc.db.one("SELECT 1 FROM audit WHERE action='pause_expired'")


def test_release_expired_normal(svc):
    cid = _promise_customer(svc)
    assert svc.inbox.release_expired_pauses() == 1
    assert svc.db.one("SELECT paused_reason FROM customers WHERE id=?", (cid,))["paused_reason"] is None


def test_credit_hold_does_not_downgrade_hard_pause(svc):
    svc.sync()
    cust = dict(svc.db.one("SELECT c.* FROM customers c JOIN invoices i ON i.customer_id=c.id "
                           "WHERE i.status='open' ORDER BY i.id LIMIT 1"))
    cust["paused_reason"] = None                            # הקריאה הישנה: לא מושהה
    svc.db.x("UPDATE customers SET paused_reason='disputed' WHERE id=?", (cust["id"],))   # בינתיים: מחלוקת
    ext = svc.db.one("SELECT external_id FROM invoices WHERE customer_id=? AND status='open'",
                     (cust["id"],))["external_id"]
    svc._hold_customer_for_credit(cust, {ext: "receipt:R1"})
    assert svc.db.one("SELECT paused_reason FROM customers WHERE id=?", (cust["id"],))["paused_reason"] == "disputed"


def test_source_guard_invoice_close_conditional():
    """הגנת-מקור: כל סגירת חשבונית ב-service מותנית ב-status='open'. חריג: «כבר שולם» ברשימת הפתוחות
    (confirm_open_list) — נבדק open לפני, בעל העסק מכריע, owner_paid_at חייב להירשם."""
    code = inspect.getsource(service_mod)
    stmts = re.findall(r'"UPDATE invoices SET status=\'closed\'.*?",\s*\(', code, re.S)
    assert len(stmts) >= 7
    bad = [s for s in stmts if "AND status='open'" not in s and "open_reviewed_at=?, owner_paid_at" not in s]
    assert not bad, bad


def test_source_guard_paused_reason_set_conditional():
    """הגנת-מקור: ב-inbox, כתיבת paused_reason=? מותנית במצב הקודם (AND paused_reason / COALESCE)."""
    code = inspect.getsource(inbox_mod)
    for m in re.finditer(r'"UPDATE customers SET paused_reason=[^"]*"', code):
        s = m.group(0)
        assert "AND paused_reason" in s or "AND COALESCE(paused_reason" in s, s
