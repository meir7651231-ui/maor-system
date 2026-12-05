"""מנהל 613: הצעת פריסה `proposed` שהמועד הראשון שלה עבר בלי אישור ⇒ `superseded` (332) — אבל:
(1) טיוטת ההצעה ללקוח («…החל מ-15.11») נשארה `pending_approval` ⇒ בעל העסק אישר ⇒ יצאה הצעה עם מועד שעבר על הסדר
שלא קיים; (2) השהיית `plan_request` נשארה בלי כרטיס (החוב קפוא בשקט); (3) השיחה נשארה `awaiting_plan_reply` ⇒
«מאשר» = plan_accept: השהיה חוזרת + טיוטה «ההסדר הועבר לאישור סופי». עכשיו: טיוטות נסגרות, ההצעה בשיחה יורדת,
ההשהיה נשארת (לא תזכורת אוטומטית למי שביקש פריסה)
עם כרטיס אחד לבעל העסק (רק כשהייתה בקשה ממתינה). הצעה חיה / שלא פגה ⇒ ביט-זהה."""
from datetime import timedelta

import pytest

from app.service import plan_expired_text
from tests.test_mgr612_corrupt_plan_offer_cleared import _offer, _state


def _expire(svc, clock, days=10):
    clock.now += timedelta(days=days)
    return svc._sweep_plans()


def _cards(svc, cid):
    return svc.db.q("SELECT body FROM messages WHERE customer_id=? AND intent='plan_proposal_expired' "
                    "AND needs_owner=1", (cid,))


def _pause(svc, cid):
    return svc.db.one("SELECT paused_reason FROM customers WHERE id=?", (cid,))["paused_reason"]


def test_pending_offer_draft_superseded_and_not_approvable(svc, clock):
    c, pid = _offer(svc)
    did = svc.db.one("SELECT id FROM drafts WHERE plan_id=? AND status='pending_approval'", (pid,))["id"]
    assert _expire(svc, clock)["expired"] == [pid]
    row = svc.db.one("SELECT status, decided_by FROM drafts WHERE id=?", (did,))
    assert (row["status"], row["decided_by"]) == ("superseded", "system:plan_expired")
    with pytest.raises(ValueError):
        svc.inbox.approve_draft(did)
    assert svc.db.one("SELECT status FROM drafts WHERE id=?", (did,))["status"] == "superseded"


def test_conversation_offer_cleared(svc, clock):
    c, pid = _offer(svc)
    assert _state(svc, c["id"])["state"] == "awaiting_plan_reply"
    _expire(svc, clock)
    st = _state(svc, c["id"])
    assert st["state"] == "idle" and st["offered_plan"] is None
    assert svc.db.q("SELECT 1 FROM audit WHERE action='plan_offer_cleared'")


def test_accept_after_expiry_no_phantom(svc, clock):
    c, pid = _offer(svc)
    _expire(svc, clock)
    last = svc.db.one("SELECT COALESCE(MAX(id),0) m FROM drafts")["m"]
    r = svc.inbound("sms", c["phone"], "מאשר")
    assert r["intent"] != "plan_accept"
    assert _pause(svc, c["id"]) != "plan_accept"
    assert not svc.db.q("SELECT 1 FROM drafts WHERE customer_id=? AND id>? AND (intent='plan_accept' OR body LIKE "
                        "'%לאישור סופי%')", (c["id"], last))


def test_plan_request_pause_kept_and_card_says_so(svc, clock):
    """לקוח שביקש פריסה ולא נענה לא מקבל תזכורת גבייה אוטומטית (test_e2e 60 יום) — ההשהיה נשארת, הכרטיס אומר."""
    c, pid = _offer(svc)
    assert _pause(svc, c["id"]) == "plan_request"
    _expire(svc, clock)
    assert _pause(svc, c["id"]) == "plan_request"
    (card,) = _cards(svc, c["id"])
    assert "מושהות" in card["body"] and "הציעו הסדר חדש" in card["body"]


def test_one_card_without_contact_details(svc, clock):
    c, pid = _offer(svc)
    _expire(svc, clock)
    svc._sweep_plans()
    svc._sweep_plans()
    (card,) = _cards(svc, c["id"])
    assert c["name"] in card["body"] and "בוטלה ולא תישלח" in card["body"]
    digits = "".join(ch for ch in c["phone"] if ch.isdigit())
    assert digits[-7:] not in card["body"]


def test_owner_created_proposal_no_card(svc, clock):
    """הצעה שבעל העסק יצר ב-/plans ולא אישר — אין בקשת לקוח ממתינה ⇒ אין כרטיס (כמו 332)."""
    svc.sync()
    pid = svc.propose_plan(1, 3)
    clock.now += timedelta(days=8)
    assert svc._sweep_plans()["expired"] == [pid]
    assert not _cards(svc, 1)


def test_other_live_plan_offer_kept(svc, clock):
    c, pid = _offer(svc)
    svc.db.x("INSERT INTO plans(customer_id, invoice_id, installments, status, created_at) VALUES(?,?,?,'approved',?)",
             (c["id"], 1, '[{"n":1,"due":"2027-06-01","amount_agorot":120000}]', "2026-11-08"))
    svc.db.x("UPDATE conversations SET offered_plan=? WHERE customer_id=?",
             ('[{"n":1,"due":"2027-06-01","amount_agorot":120000}]', c["id"]))
    _expire(svc, clock)
    assert svc.db.one("SELECT status FROM plans WHERE id=?", (pid,))["status"] == "superseded"
    st = _state(svc, c["id"])
    assert st["state"] == "awaiting_plan_reply" and "2027-06-01" in st["offered_plan"]


def test_not_expired_bit_identical(svc, clock):
    c, pid = _offer(svc)
    before = (_state(svc, c["id"])["state"], _pause(svc, c["id"]))
    assert _expire(svc, clock, days=3)["expired"] == []
    assert (_state(svc, c["id"])["state"], _pause(svc, c["id"])) == before
    assert svc.db.one("SELECT status FROM drafts WHERE plan_id=?", (pid,))["status"] == "pending_approval"
    assert not _cards(svc, c["id"])


def test_text_and_ui_title():
    assert "לקוח ביקש/ה" in plan_expired_text(None)
    assert "מושהות" in plan_expired_text("דנה") and "מושהות" not in plan_expired_text("דנה", paused=False)
    from pathlib import Path
    ts = (Path(__file__).resolve().parent.parent / "web/src/lib/notices.ts").read_text(encoding="utf-8")
    assert "plan_proposal_expired:" in ts
