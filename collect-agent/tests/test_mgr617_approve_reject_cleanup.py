"""מנהל 617 (STATUS 616 «הבא» 4): `_approve_plan_claimed` דוחה הסדר ⇒ `superseded` בשלושה מסלולים — לוח פגום (603),
תאריכים שעברו (critic 30), היתרה השתנתה (§4.6). כמו 612/613 נשארו שני דברים תקועים: (1) טיוטת ההצעה בתור «תשובות
ללקוחות» נשארה `pending_approval` — כרטיס רפאים על הסדר שלא קיים; (2) השיחה נשארה `awaiting_plan_reply` ⇒ «מאשר» של
הלקוח = plan_accept: השהיה `plan_accept` + טיוטה «ההסדר הועבר לאישור סופי» על הסדר שבוטל. עכשיו: הטיוטות נסגרות
(`system:plan_superseded`) וההצעה בשיחה יורדת. אישור תקין ⇒ ביט-זהה."""
from datetime import timedelta

import pytest

from tests.test_mgr612_corrupt_plan_offer_cleared import _offer, _state


def _break(svc, clock, c, pid, how):
    svc.refresh_customer = lambda cid: True   # בלי ספק חיצוני — מה שנבדק הוא מה שקורה אחרי הדחייה
    if how == "amount":
        svc.db.x("UPDATE invoices SET amount_agorot=amount_agorot+100 WHERE customer_id=? AND status='open'",
                 (c["id"],))
    elif how == "dates":
        clock.now += timedelta(days=8)   # המועד הראשון (+7) עבר, לפני שהתכנון היומי הספיק לפוג אותו
    else:
        svc.db.x("UPDATE plans SET installments='[]' WHERE id=?", (pid,))


HOWS = ["amount", "dates", "corrupt"]


@pytest.mark.parametrize("how", HOWS)
def test_reject_closes_queued_offer_draft(svc, clock, how):
    c, pid = _offer(svc)
    did = svc.db.one("SELECT id FROM drafts WHERE plan_id=? AND status='pending_approval'", (pid,))["id"]
    _break(svc, clock, c, pid, how)
    with pytest.raises(ValueError):
        svc.approve_plan(pid, confirm_amount=True)
    assert svc.db.one("SELECT status FROM plans WHERE id=?", (pid,))["status"] == "superseded"
    row = svc.db.one("SELECT status, decided_by FROM drafts WHERE id=?", (did,))
    assert (row["status"], row["decided_by"]) == ("superseded", "system:plan_superseded")
    assert not svc.db.q("SELECT 1 FROM drafts WHERE customer_id=? AND status='pending_approval'", (c["id"],))
    with pytest.raises(ValueError):
        svc.inbox.approve_draft(did)


@pytest.mark.parametrize("how", HOWS)
def test_reject_clears_conversation_offer(svc, clock, how):
    c, pid = _offer(svc)
    assert _state(svc, c["id"])["state"] == "awaiting_plan_reply"
    _break(svc, clock, c, pid, how)
    with pytest.raises(ValueError):
        svc.approve_plan(pid, confirm_amount=True)
    st = _state(svc, c["id"])
    assert st["state"] == "idle" and st["offered_plan"] is None
    assert svc.db.q("SELECT 1 FROM audit WHERE action='plan_offer_cleared'")


@pytest.mark.parametrize("how", HOWS)
def test_accept_after_reject_no_phantom(svc, clock, how):
    c, pid = _offer(svc)
    _break(svc, clock, c, pid, how)
    with pytest.raises(ValueError):
        svc.approve_plan(pid, confirm_amount=True)
    last = svc.db.one("SELECT COALESCE(MAX(id),0) m FROM drafts")["m"]
    r = svc.inbound("sms", c["phone"], "מאשר")
    assert r["intent"] != "plan_accept"
    assert svc.db.one("SELECT paused_reason FROM customers WHERE id=?", (c["id"],))["paused_reason"] != "plan_accept"
    assert not svc.db.q("SELECT 1 FROM drafts WHERE customer_id=? AND id>? AND (intent='plan_accept' OR body LIKE "
                        "'%לאישור סופי%')", (c["id"], last))


def test_other_live_plan_offer_kept_on_amount_change(svc, clock):
    """הצעה בשיחה שאינה הלוח של ההסדר שנדחה (הסדר חי אחר) ⇒ לא נוגעים."""
    c, pid = _offer(svc)
    other = '[{"n":1,"due":"2027-06-01","amount_agorot":120000}]'
    svc.db.x("INSERT INTO plans(customer_id, invoice_id, installments, status, created_at) VALUES(?,?,?,'approved',?)",
             (c["id"], 1, other, "2026-11-08"))
    svc.db.x("UPDATE conversations SET offered_plan=? WHERE customer_id=?", (other, c["id"]))
    _break(svc, clock, c, pid, "amount")
    with pytest.raises(ValueError):
        svc.approve_plan(pid, confirm_amount=True)
    st = _state(svc, c["id"])
    assert st["state"] == "awaiting_plan_reply" and "2027-06-01" in st["offered_plan"]


def test_successful_approve_unchanged(svc, clock):
    c, pid = _offer(svc)
    out = svc.approve_plan(pid)
    assert svc.db.one("SELECT status FROM plans WHERE id=?", (pid,))["status"] == "approved"
    assert out["draft_status"] in ("sent_dry_run", "approved")
    assert _state(svc, c["id"])["state"] == "awaiting_plan_reply"
    assert not svc.db.q("SELECT 1 FROM drafts WHERE decided_by='system:plan_superseded'")


def test_source_ratchet_no_bare_supersede_in_approve():
    """הגנת-מקור: כל דחייה ב-`_approve_plan_claimed` עוברת דרך `_supersede_claimed_plan`."""
    import inspect

    from app.service import CollectService
    src = inspect.getsource(CollectService._approve_plan_claimed)
    assert "SET status='superseded' WHERE id=? AND status='approving'" not in src
    assert src.count("_supersede_claimed_plan(") == 3
