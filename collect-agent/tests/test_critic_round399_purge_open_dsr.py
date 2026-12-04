"""מבקר סבב 399 (NNNNN 🟠): `app/service.py` → `_purge_rows` לא בודק בקשת פרטיות פתוחה (`dsr`, status='open').
לקוח שחובו נסגר לפני 90+ יום ושלח בקשת **עיון** (§13) או **תיקון** ⇒ ההתממה רצה בתוך 30 יום המענה החוקיים:
שם/טלפון/מייל נמחקים, «⬇ ייצוא מידע» כבר ריק, מרשם ה-DSR מציג בקשה פתוחה בלי לקוח (customer=None, 30 יום),
וכרטיס «התקבלה בקשת עיון…» בתור **מרוקן** (body='') אבל עדיין needs_owner=1. `_has_open_card` דוחה רק על טיוטה
דחופה. בקשת **מחיקה** — ההתממה עצמה עונה עליה (לא נבדק כאן). הצעה: בקשת access/correction פתוחה ⇒ דחיית ההתממה
(כמו `purge_deferred_open_card`, עם תקרה), ולסגירת הבקשה — התממה בריצה הבאה."""
from datetime import timedelta

import pytest

from app import dsr


@pytest.fixture
def closed_cust(svc, clock):
    svc.sync()
    c = svc.db.one("SELECT * FROM customers WHERE phone LIKE '05%' AND opted_out=0 ORDER BY id")
    for i in svc.db.q("SELECT id FROM invoices WHERE customer_id=? AND status='open'", (c["id"],)):
        svc.mark_paid_outside(i["id"])
    clock.now += timedelta(days=95)
    return c


def test_control_purged_without_dsr(svc, closed_cust):
    assert svc.purge_closed()["customers"] >= 1
    assert svc.db.one("SELECT phone FROM customers WHERE id=?", (closed_cust["id"],))["phone"] is None


@pytest.mark.xfail(strict=True, reason="NNNNN: התממה בזמן בקשת עיון/תיקון פתוחה")
@pytest.mark.parametrize("kind", ["access", "correction"])
def test_open_dsr_defers_purge(svc, closed_cust, kind):
    dsr.open_request(svc, closed_cust["id"], kind, "sms", note="בקשה מהלקוח")
    svc.purge_closed()
    row = svc.db.one("SELECT name, phone FROM customers WHERE id=?", (closed_cust["id"],))
    card = svc.db.one("SELECT body FROM messages WHERE message_id LIKE 'dsr:%'")
    assert row["phone"] == closed_cust["phone"] and card["body"]
