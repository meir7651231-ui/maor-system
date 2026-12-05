"""מנהל 477 (STATUS 474–476 «הבא» מנוע): אותה סריקה של 474 ל-`UPDATE reminders`/`UPDATE plans`.

מסלולים שבחרו שורה במצב X ואז דרסו לפי מזהה בלבד:
• `_invalidate` (אישור פג/נוסח השתנה/CSV ישן) — תזכורת שריצה מקבילה כבר תפסה (sending) חזרה ל«ממתינה לאישור»
  ⇒ בעל העסק מאשר שוב משהו שכבר בדרך ⇒ שליחה כפולה.
• `_rebuild_for_amount` — שכתב נוסח וסכום של תזכורת שבאמצע שליחה (היומן הראה נוסח שלא יצא).
• `_refresh_before_send` (העוגן נסגר) וחסימת לקוח ב-dispatch — «בוטלה» על תזכורת שבדרך.
• שינוי מטבע — הסדר שהושלם/הוחמץ בינתיים נדרס ל«הוחלף».
• דחיית הלקוח (inbox) — הסדר שבעל העסק תופס לאישור (approving) נדרס ל«נדחה».
• אישור הסדר — תפיסה שפגה באמצע (_recover_stuck_plans) ⇒ הטיוטה נשלחה בכל זאת.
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


def _st(svc, rid):
    return svc._reminder(rid)["status"]


def test_invalidate_skips_claimed_reminder(svc):
    r = _approved(svc)
    svc.db.x("UPDATE reminders SET status='sending' WHERE id=?", (r["id"],))   # ריצה מקבילה תפסה
    assert svc._invalidate(r, "approval_expired") is False
    assert _st(svc, r["id"]) == "sending"
    assert svc._reminder(r["id"])["approved_hash"]                          # האישור לא נמחק
    assert svc.db.one("SELECT 1 FROM audit WHERE action='reminder_update_skipped'")
    assert not svc.db.one("SELECT 1 FROM audit WHERE action='approval_expired'")


def test_invalidate_normal(svc):
    r = _approved(svc)
    assert svc._invalidate(r, "approval_expired") is True
    assert _st(svc, r["id"]) == "pending_approval"


def test_rebuild_does_not_rewrite_in_flight(svc):
    r = _approved(svc)
    before = svc._reminder(r["id"])["payload"]
    svc.db.x("UPDATE reminders SET status='sending' WHERE id=?", (r["id"],))
    inv = dict(svc._invoice(r["invoice_id"]))
    inv["amount_agorot"] += 10_000
    assert svc._rebuild_for_amount(r, [inv]) == "skipped"
    row = svc._reminder(r["id"])
    assert (row["status"], row["payload"]) == ("sending", before)


def test_rebuild_normal_returns_to_approval(svc):
    r = _approved(svc)
    inv = dict(svc._invoice(r["invoice_id"]))
    inv["amount_agorot"] += 10_000
    assert svc._rebuild_for_amount(r, [inv]) == "changed"
    assert _st(svc, r["id"]) == "pending_approval"


def test_refresh_closed_does_not_cancel_in_flight(svc):
    r = _approved(svc)
    svc.db.x("UPDATE invoices SET status='closed' WHERE id=?", (r["invoice_id"],))
    svc.db.x("UPDATE reminders SET status='sending' WHERE id=?", (r["id"],))
    assert svc._refresh_before_send(r) == "closed"
    assert _st(svc, r["id"]) == "sending"


def _plan(svc, status="approved"):
    svc.sync()
    inv = svc.db.one("SELECT id, customer_id FROM invoices WHERE status='open' ORDER BY id LIMIT 1")
    pid = svc.db.x("INSERT INTO plans(customer_id,invoice_id,installments,status,created_at) "
                   "VALUES(?,?,'[]',?,'2026-11-08T10:00:00')", (inv["customer_id"], inv["id"], status))
    return pid, inv


def test_currency_change_does_not_override_completed_plan(svc):
    pid, inv = _plan(svc)
    real = svc.db.q

    def q(sql, args=()):
        rows = real(sql, args)
        if "FROM plans WHERE status='approved'" in sql:   # הושלם בין ה-SELECT לעדכון
            svc.db.x("UPDATE plans SET status='completed' WHERE id=?", (pid,))
        return rows
    svc.db.q = q
    try:
        svc._note_currency_change(inv["id"], "ILS", "USD", 100_000, 100_000)
    finally:
        svc.db.q = real
    assert svc.db.one("SELECT status FROM plans WHERE id=?", (pid,))["status"] == "completed"


def test_currency_change_supersedes_approved_plan(svc):
    pid, inv = _plan(svc)
    svc._note_currency_change(inv["id"], "ILS", "USD", 100_000, 100_000)
    assert svc.db.one("SELECT status FROM plans WHERE id=?", (pid,))["status"] == "superseded"


def test_source_guard_no_unconditional_reminder_status():
    """הגנת-מקור: כל `UPDATE reminders SET status=… WHERE …` ב-service מותנה במצב. חריגים מוצדקים: סימון «נשלחה»
    אחרי שליחה בפועל (sent_dry_run — ההודעה יצאה, הראיה חייבת להירשם) ובנייה-מחדש שכבר נבדקה מול sent."""
    code = inspect.getsource(service_mod)
    stmts = re.findall(r'"UPDATE reminders SET status=[^;]*?\)', code)
    bad = [s for s in stmts if "WHERE" in s and "status" not in s.split("WHERE", 1)[-1]
           and "sent_dry_run" not in s and "template_key" not in s]
    assert not bad, bad


def test_source_guard_plans_conditional():
    for mod in (service_mod, inbox_mod):
        code = inspect.getsource(mod)
        for m in re.finditer(r'"UPDATE plans SET status=[^"]*"', code):
            s = m.group(0)
            assert "AND status" in s or "status IN" in s.split("WHERE", 1)[-1], s
