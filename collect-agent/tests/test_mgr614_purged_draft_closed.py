"""מנהל 614 (מבקר 398 · MMMMM🟡): טיוטה ממתינה של לקוח שהותמם ⇒ superseded (system:purged), יוצאת מהתור,
לא ניתנת לאישור (הסבר מדויק), השיחה ⇒ idle, יומן פעם אחת; ריפוי של DB שהותמם לפני 614; לקוח לא מותמם ביט-זהה."""
from dataclasses import replace
from datetime import timedelta

import pytest


def _setup(svc, clock, *, purge=True):
    svc.sync()
    c = svc.db.one("SELECT * FROM customers WHERE phone LIKE '05%' AND opted_out=0 ORDER BY id")
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat())
    svc.inbound("sms", c["phone"], "יש לי שאלה לגבי החשבונית, תתקשרו אליי בבקשה")
    did = next(d["id"] for d in svc.inbox.drafts() if d["customer_id"] == c["id"])
    if purge:
        for i in svc.db.q("SELECT id FROM invoices WHERE customer_id=? AND status='open'", (c["id"],)):
            svc.mark_paid_outside(i["id"])
        clock.now += timedelta(days=100)
        assert svc.purge_closed()["customers"] >= 1
    return c, did


def test_status_superseded_by_purge(svc, fake_gi, clock):
    c, did = _setup(svc, clock)
    d = svc.db.one("SELECT status, decided_by, decided_at FROM drafts WHERE id=?", (did,))
    assert (d["status"], d["decided_by"]) == ("superseded", "system:purged")
    assert d["decided_at"]


def test_approve_explains_purge(svc, fake_gi, clock):
    _, did = _setup(svc, clock)
    with pytest.raises(ValueError, match="תקופת השמירה"):
        svc.inbox.approve_draft(did, body="שלום")


def test_audit_once_and_idempotent(svc, fake_gi, clock):
    c, _ = _setup(svc, clock)
    svc.purge_closed()
    svc.purge_closed()
    n = svc.db.one("SELECT COUNT(*) n FROM audit WHERE action='drafts_purged'")["n"]
    assert n >= 1
    assert svc.db.one("SELECT COUNT(*) n FROM audit WHERE action='drafts_purged' AND detail LIKE ?",
                      (f'%"customer_id": {c["id"]},%',))["n"] == 1


def test_conversation_idle(svc, fake_gi, clock):
    c, _ = _setup(svc, clock)
    row = svc.db.one("SELECT state, offered_plan FROM conversations WHERE customer_id=?", (c["id"],))
    assert row is None or (row["state"] in ("idle", "opted_out") and row["offered_plan"] is None)


def test_heals_pre_614_ghost(svc, fake_gi, clock):
    """DB שהותמם לפני 614: טיוטה ממתינה על לקוח מותמם ⇒ נסגרת בהרצת ה-purge הבאה."""
    c, did = _setup(svc, clock)
    svc.db.x("UPDATE drafts SET status='approved', decided_by='owner' WHERE id=?", (did,))
    svc.purge_closed()
    assert svc.db.one("SELECT status FROM drafts WHERE id=?", (did,))["status"] == "superseded"


def test_not_purged_untouched(svc, fake_gi, clock):
    c, did = _setup(svc, clock, purge=False)
    svc.purge_closed()
    assert svc.db.one("SELECT status FROM drafts WHERE id=?", (did,))["status"] in ("pending_approval", "needs_owner")
    assert did in [d["id"] for d in svc.inbox.drafts()]


def test_sending_untouched(svc, fake_gi, clock):
    c, did = _setup(svc, clock, purge=False)
    svc.db.x("UPDATE drafts SET status='sending' WHERE id=?", (did,))
    svc.db.x("UPDATE customers SET purged_at='2026-01-01T00:00:00' WHERE id=?", (c["id"],))
    svc.purge_closed()
    assert svc.db.one("SELECT status FROM drafts WHERE id=?", (did,))["status"] == "sending"
