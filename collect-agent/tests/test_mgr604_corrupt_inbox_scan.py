"""מנהל 604 — «הבא (4)» של 603: סריקת JSON שמור ללא הגנה ב-`inbox.py`.

הממצאים (שורה פגומה אחת — DB שנערך ידנית / שחזור חלקי / כתיבה שנקטעה):
  א. `assign_shared_card` — payload / linked_customers פגום ⇒ 500, גם ב-«טופל» (owner_message_done ⇒ «אף אחד»).
     עכשיו: שיוך ⇒ 409 בעברית (לא מנחשים); «אף אחד»/«טופל» ⇒ הכרטיס נסגר + יומן shared_card_corrupt.
  ב. `_recover_stuck_assigns` — assign_claim פגום (לא מילון / customer חסר) ⇒ KeyError/TypeError הפיל את השחזור
     ואיתו את plan()/dispatch() בכל הפעלה. עכשיו: הכרטיס חוזר ל«דורש טיפול» + יומן assign_claim_corrupt, פעם אחת.
  ג. `_withdraw_if_stale` — installments פגום בהסדר של טיוטה מאושרת ⇒ חריגה הפילה את ריצת השליחה. עכשיו fail-closed:
     ההצעה בוטלה (לא נשלח ללקוח לוח שבור).
  ד. `_try_send` ⇒ `_mark_plan_offered` על installments פגום ⇒ חריגה **אחרי שההודעה יצאה**. עכשיו: יומן בלבד.
     (ג׳ תופס לפני השליחה; ד׳ — הגנה לעומק אם הלוח נפגם בין הבדיקה לשליחה.)
  ה. `_plan_accept_currency_check` — detail מקונן-עמוק / רשימה ⇒ RecursionError/TypeError לא נתפסו."""
from __future__ import annotations

import json
from dataclasses import replace
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from app.inbox import CORRUPT_CARD_HE, _card_tags, _linked_ids, _plan_items_ok
from app.main import create_app
from tests.conftest import AUTH, OWNER_TOKEN
from tests.test_critic_round279_claim_then_fail import _card
from tests.test_mgr446_plan_offer_marked_on_send import _queued

DEEP = "[" * 5000 + "]" * 5000
JUNK_PAYLOAD = ("{bad", DEEP, "[1,2]", '{"linked_customers": 5}', '{"linked_customers": [1, 2]}',
                '{"linked_customers": [{"id": "x"}]}', '{"linked_customers": [{"zz": 1}]}')
JUNK_PLAN = ("{bad", DEEP, '{"a":1}', "[1,2]", '[{"zz":1}]', "[]", '[{"n":1,"due":"x","amount_agorot":5}]')


def _api(svc):
    return TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH, raise_server_exceptions=False)


def test_helpers():
    assert _linked_ids({"linked_customers": [{"id": 3}, {"id": 4}]}) == [3, 4]
    assert _linked_ids({}) == []
    for bad in (5, [1], [{"id": "3"}], [{"id": True}], [{}], "x"):
        assert _linked_ids({"linked_customers": bad}) is None, bad
    assert _plan_items_ok([{"n": 1, "due": "2026-12-01", "amount_agorot": 100}])
    for bad in (None, [], [1], [{"n": 1}], [{"n": 1, "due": "x", "amount_agorot": 1}],
                [{"n": 1, "due": None, "amount_agorot": 1}], {"n": 1}):
        assert not _plan_items_ok(bad), bad


def _corrupt_card(svc, payload):
    card, ids = _card(svc)
    svc.db.x("UPDATE messages SET payload=? WHERE id=?", (payload, card))
    return card, ids


@pytest.mark.parametrize("junk", JUNK_PAYLOAD)
def test_assign_corrupt_card_is_409_hebrew(svc, junk):
    card, ids = _corrupt_card(svc, junk)
    with pytest.raises(ValueError, match="נתוני הכרטיס פגומים"):
        svc.inbox.assign_shared_card(card, ids[0])
    # לא נגענו: הכרטיס עדיין דורש טיפול
    assert svc.db.one("SELECT needs_owner FROM messages WHERE id=?", (card,))["needs_owner"] == 1
    r = _api(svc).post(f"/owner/shared-cards/{card}/assign", json={"customer_id": ids[0]})
    assert r.status_code == 409 and r.json()["detail"] == CORRUPT_CARD_HE


@pytest.mark.parametrize("junk", JUNK_PAYLOAD)
def test_nobody_on_corrupt_card_closes_it(svc, junk):
    card, _ = _corrupt_card(svc, junk)
    out = svc.inbox.assign_shared_card(card, None)
    assert out["assigned"] is None
    assert svc.db.one("SELECT needs_owner FROM messages WHERE id=?", (card,))["needs_owner"] == 0
    assert svc.db.one("SELECT 1 FROM audit WHERE action='shared_card_corrupt'")


def test_done_on_corrupt_card_via_api(svc):
    card, _ = _corrupt_card(svc, DEEP)
    r = _api(svc).post(f"/owner/inbox/{card}/done")
    assert r.status_code == 200, r.text
    assert svc.db.one("SELECT needs_owner FROM messages WHERE id=?", (card,))["needs_owner"] == 0


def test_valid_card_bit_identical(svc):
    """בקרה: כרטיס תקין — שיוך כרגיל, בלי יומן corrupt."""
    card, ids = _card(svc)
    svc.inbox.assign_shared_card(card, ids[0])
    assert not svc.db.one("SELECT 1 FROM audit WHERE action='shared_card_corrupt'")


@pytest.mark.parametrize("claim", [{"customer": "a"}, {"marker": 1}, {"customer": True}, {"customer": None},
                                   {"customer": 5, "released": "x", "linked": 7}])
def test_corrupt_assign_claim_does_not_break_dispatch(svc, clock, claim):
    """הסינון ב-SQL (json_extract של assign_claim.at) מעביר רק מילון עם at — מה שנשאר: customer שבור/חסר."""
    card, ids = _card(svc)
    d = json.loads(svc.db.one("SELECT payload FROM messages WHERE id=?", (card,))["payload"] or "{}")
    if claim.get("customer") == 5:
        claim = {**claim, "customer": ids[0]}   # customer תקין, released/linked שבורים ⇒ השחזור הרגיל רץ
    d["assign_claim"] = {**claim, "at": (clock.now - timedelta(days=1)).isoformat()}
    svc.db.x("UPDATE messages SET needs_owner=0, payload=? WHERE id=?", (json.dumps(d), card))
    assert svc.inbox._recover_stuck_assigns() == 1
    assert svc.db.one("SELECT needs_owner FROM messages WHERE id=?", (card,))["needs_owner"] == 1
    corrupt = svc.db.one("SELECT 1 FROM audit WHERE action='assign_claim_corrupt'")
    good = type(claim.get("customer")) is int and claim["customer"] in ids
    assert bool(corrupt) == (not good)
    assert svc.inbox._recover_stuck_assigns() == 0      # פעם אחת בלבד
    clock.now += timedelta(days=1)
    svc.plan()
    svc.dispatch()   # לא נופל


def _approved_queued_offer(svc, junk):
    cid, pid = _queued(svc)
    svc.db.x("UPDATE plans SET installments=? WHERE id=?", (junk, pid))
    svc.s = replace(svc.s, trial_start="")
    return cid, pid


@pytest.mark.parametrize("junk", JUNK_PLAN)
def test_corrupt_plan_in_queued_offer_withdrawn_not_crash(svc, junk):
    cid, pid = _approved_queued_offer(svc, junk)
    svc.dispatch()
    d = svc.db.one("SELECT status FROM drafts WHERE plan_id=?", (pid,))
    assert d["status"] == "rejected"          # fail-closed: לוח שבור לא יוצא ללקוח
    assert svc.db.one("SELECT status FROM plans WHERE id=?", (pid,))["status"] == "rejected"
    assert not svc.db.one("SELECT 1 FROM outbox WHERE customer_id=?", (cid,)) if _has(svc, "outbox") else True


def _has(svc, table):
    return bool(svc.db.one("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)))


@pytest.mark.parametrize("junk", JUNK_PLAN)
def test_mark_offered_after_send_survives_corrupt_plan(svc, junk):
    """הלוח נפגם בין בדיקת הטריות לשליחה ⇒ ההודעה יצאה, אין חריגה, יומן plan_corrupt."""
    cid, pid = _queued(svc)
    svc.s = replace(svc.s, trial_start="")
    orig = svc.inbox._withdraw_if_stale

    def corrupt_then_check(dr):
        out = orig(dr)
        svc.db.x("UPDATE plans SET installments=? WHERE id=?", (junk, pid))
        return out
    svc.inbox._withdraw_if_stale = corrupt_then_check
    svc.dispatch()
    assert svc.db.one("SELECT status FROM drafts WHERE plan_id=?", (pid,))["status"] == "sent_dry_run"
    assert svc.db.one("SELECT 1 FROM audit WHERE action='plan_corrupt' "
                      "AND json_extract(detail,'$.where')='mark_offered'")


def test_valid_queued_offer_bit_identical(svc):
    cid, pid = _queued(svc)
    svc.s = replace(svc.s, trial_start="")
    svc.dispatch()
    assert svc.db.one("SELECT status FROM drafts WHERE plan_id=?", (pid,))["status"] == "sent_dry_run"
    assert svc.db.one("SELECT state FROM conversations WHERE customer_id=?", (cid,))["state"] == "awaiting_plan_reply"
    assert not svc.db.one("SELECT 1 FROM audit WHERE action='plan_corrupt'")


@pytest.mark.parametrize("detail", [DEEP, "[1,2]", '{"plans_superseded": 5}'])
def test_currency_check_survives_corrupt_detail(svc, detail):
    cid, pid = _queued(svc)
    svc.db.x("UPDATE plans SET status='superseded' WHERE id=?", (pid,))
    svc.db.x("INSERT INTO audit(at, actor, action, detail) VALUES(?, 'system', 'currency_changed', ?)",
             (svc.clock().isoformat(), detail))
    cust = svc.db.one("SELECT * FROM customers WHERE id=?", (cid,))
    sentinel = object()
    assert svc.inbox._plan_accept_currency_check(cust, sentinel) is sentinel


def test_card_tags_survives_deep_json():
    assert _card_tags({"tags": DEEP}) == [] and _card_tags({"tags": '["paid_foreign_currency"]'}) == [
        "paid_foreign_currency"]
