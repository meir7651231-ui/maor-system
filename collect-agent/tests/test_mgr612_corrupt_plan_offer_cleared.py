"""מנהל 612 — מבקר 397 LLLLL 🟠: 610 שחרר הסדר פגום (superseded + כרטיס «התזכורות חוזרות») אבל השיחה נשארה
`awaiting_plan_reply` ⇒ «מאשר» של הלקוח = plan_accept על הסדר שלא קיים: השהיה חוזרת, כרטיס «✅ אישר/ה…» וטיוטה
«ההסדר הועבר לאישור סופי…» (רגרסיית 204). עכשיו: `_clear_corrupt_plan_offer` — אין ללקוח הסדר חי אחר ⇒ idle
(מותנה במצב) + יומן `plan_offer_cleared` (why: corrupt); טיוטות ההצעה הממתינות של ההסדר נסגרות. תקין ⇒ ביט-זהה."""
from dataclasses import replace
from datetime import timedelta

import pytest

from tests.test_mgr602_corrupt_plans_dispatch import JUNK


def _active(svc):
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat())


def _offer(svc):
    svc.sync()
    c = svc.db.one("SELECT * FROM customers WHERE phone LIKE '05%' AND opted_out=0 ORDER BY id")
    _active(svc)
    svc.inbound("sms", c["phone"], "אפשר לפרוס את זה לתשלומים?")
    pid = svc.db.one("SELECT id FROM plans WHERE customer_id=? ORDER BY id DESC", (c["id"],))["id"]
    return c, pid


def _state(svc, cid):
    return svc.db.one("SELECT state, offered_plan FROM conversations WHERE customer_id=?", (cid,))


def _cleared(svc, pid):
    return [r for r in svc.db.q("SELECT detail FROM audit WHERE action='plan_offer_cleared'")
            if '"corrupt"' in r["detail"] and (f'"plan": {pid}' in r["detail"] or f'"plan":{pid}' in r["detail"])]


@pytest.mark.parametrize("junk", JUNK[:6], ids=lambda j: j[:12])
def test_offer_cleared_on_corrupt_release(svc, junk):
    c, pid = _offer(svc)
    svc.approve_plan(pid)
    assert _state(svc, c["id"])["state"] == "awaiting_plan_reply"
    svc.db.x("UPDATE plans SET installments=? WHERE id=?", (junk, pid))
    svc.plan()
    assert svc.db.one("SELECT status FROM plans WHERE id=?", (pid,))["status"] == "superseded"
    st = _state(svc, c["id"])
    assert st["state"] == "idle" and st["offered_plan"] is None
    assert len(_cleared(svc, pid)) == 1
    svc.plan()   # פעם אחת
    assert len(_cleared(svc, pid)) == 1


def test_accept_after_release_no_plan_accept_card_or_draft(svc):
    c, pid = _offer(svc)
    svc.approve_plan(pid)
    svc.db.x("UPDATE plans SET installments='{not json' WHERE id=?", (pid,))
    svc.plan()
    last = svc.db.one("SELECT COALESCE(MAX(id),0) m FROM drafts")["m"]
    r = svc.inbound("sms", c["phone"], "מאשר")
    assert r["intent"] != "plan_accept"
    assert svc.db.one("SELECT paused_reason FROM customers WHERE id=?", (c["id"],))["paused_reason"] != "plan_accept"
    assert not svc.db.q("SELECT 1 FROM messages WHERE customer_id=? AND intent='plan_accept'", (c["id"],))
    assert not svc.db.q("SELECT 1 FROM drafts WHERE customer_id=? AND id>? AND (intent='plan_accept' OR body LIKE "
                        "'%לאישור סופי%')", (c["id"], last))


def test_other_live_plan_offer_untouched(svc):
    """יש ללקוח הסדר חי אחר ⇒ ההצעה שבשיחה אולי שלו — לא נוגעים."""
    c, pid = _offer(svc)
    svc.approve_plan(pid)
    before = _state(svc, c["id"])
    svc.db.x("INSERT INTO plans(customer_id, invoice_id, installments, status, created_at) "
                     "SELECT customer_id, invoice_id, installments, 'proposed', created_at FROM plans WHERE id=?",
                     (pid,))
    svc.db.x("UPDATE plans SET installments='{not json' WHERE id=?", (pid,))
    svc._sweep_plans()
    assert svc.db.one("SELECT status FROM plans WHERE id=?", (pid,))["status"] == "superseded"
    after = _state(svc, c["id"])
    assert (after["state"], after["offered_plan"]) == (before["state"], before["offered_plan"])
    assert not _cleared(svc, pid)


def test_pending_offer_draft_superseded(svc):
    c, pid = _offer(svc)
    drafts = svc.db.q("SELECT id FROM drafts WHERE plan_id=? AND status IN ('pending_approval','needs_owner')", (pid,))
    assert drafts, "צריכה להיות טיוטת הצעה ממתינה לאישור"
    svc.db.x("UPDATE plans SET installments='{not json' WHERE id=?", (pid,))
    svc._sweep_plans()
    for d in drafts:
        row = svc.db.one("SELECT status, decided_by FROM drafts WHERE id=?", (d["id"],))
        assert (row["status"], row["decided_by"]) == ("superseded", "system:plan_corrupt")


def test_valid_plan_offer_bit_identical(svc):
    c, pid = _offer(svc)
    svc.approve_plan(pid)
    before = _state(svc, c["id"])
    svc.plan()
    after = _state(svc, c["id"])
    assert (after["state"], after["offered_plan"]) == (before["state"], before["offered_plan"])
    assert not svc.db.q("SELECT 1 FROM audit WHERE action='plan_offer_cleared'")


def test_idle_conversation_untouched(svc):
    """הלקוח כבר ענה בינתיים (idle/אחר) ⇒ אין עדכון ואין יומן."""
    c, pid = _offer(svc)
    svc.approve_plan(pid)
    svc.db.x("UPDATE conversations SET state='disputed' WHERE customer_id=?", (c["id"],))
    svc.db.x("UPDATE plans SET installments='{not json' WHERE id=?", (pid,))
    svc._sweep_plans()
    assert _state(svc, c["id"])["state"] == "disputed"
    assert not _cleared(svc, pid)
