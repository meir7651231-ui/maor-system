"""מנהל 615 (מבקר 399 · NNNNN🟠): בקשת עיון/תיקון פתוחה דוחה את ההתממה; סגירת הבקשה ⇒ התממה בריצה הבאה;
מחיקה לא דוחה; תקרה 2×RETENTION_DAYS; יומן `purge_deferred_open_dsr` פעם אחת."""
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


def _phone(svc, cid):
    return svc.db.one("SELECT phone FROM customers WHERE id=?", (cid,))["phone"]


def test_close_request_then_purged(svc, closed_cust):
    rid = dsr.open_request(svc, closed_cust["id"], "access", "sms")
    svc.purge_closed()
    assert _phone(svc, closed_cust["id"]) == closed_cust["phone"]
    dsr.close_request(svc, rid, "נשלח ייצוא מידע ללקוח")
    svc.purge_closed()
    assert _phone(svc, closed_cust["id"]) is None


def test_deletion_request_does_not_defer(svc, closed_cust):
    dsr.open_request(svc, closed_cust["id"], "deletion", "sms")
    svc.purge_closed()
    assert _phone(svc, closed_cust["id"]) is None


def test_audit_once(svc, closed_cust):
    dsr.open_request(svc, closed_cust["id"], "correction", "sms")
    svc.purge_closed()
    svc.purge_closed()
    n = svc.db.one("SELECT COUNT(*) n FROM audit WHERE action='purge_deferred_open_dsr'")["n"]
    assert n == 1


def test_ceiling_stale_request_no_longer_defers(svc, closed_cust, clock):
    dsr.open_request(svc, closed_cust["id"], "access", "sms")
    clock.now += timedelta(days=181)
    svc.purge_closed()
    assert _phone(svc, closed_cust["id"]) is None


def test_other_customers_dsr_does_not_defer(svc, closed_cust):
    other = svc.db.one("SELECT id FROM customers WHERE id<>? ORDER BY id", (closed_cust["id"],))
    dsr.open_request(svc, other["id"], "access", "sms")
    svc.purge_closed()
    assert _phone(svc, closed_cust["id"]) is None
