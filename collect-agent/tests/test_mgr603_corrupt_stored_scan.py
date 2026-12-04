"""מנהל 603 — «הבא (3)» של 602: המשך סריקת JSON שמור ללא הגנה ב-`service.py`.

הממצאים (כל אחד — שורה פגומה אחת: DB שנערך ידנית / שחזור חלקי / כתיבה שנקטעה):
  א. `_clear_plan_offer` (נקרא מהתכנון היומי כשהסדר הושלם/הוחמץ) פענח `conversations.offered_plan` בלי הגנה ⇒
     **התכנון היומי נפל באמצע**, אחרי שההסדר כבר סומן completed — אף תזכורת לא תוכננה לשאר הלקוחות.
  ב. `GET /reminders/{id}/preview` — payload פגום ⇒ 500 (עכשיו: corrupt:true, בלי הודעות).
  ג. `approve_plan` — installments פגום ⇒ KeyError/ValueError גולמי (404 «לא נמצא» / הודעת Python) ⇒ עכשיו 409 בעברית
     וההסדר superseded (לא נשלח ללקוח לוח שבור).
  ד. `decide_promise_request` — detail בלי requested/until ⇒ KeyError ⇒ 404 «לא נמצא» מטעה ⇒ עכשיו 409 בעברית.
  ה. `_promise_decision_notice` — owner_actions פגום בטיוטה ⇒ ההכרעה כולה נפלה (rollback) ⇒ עכשיו מדולג.
  ו. `_moved_landing` (עמוד ציבורי /p/) — detail מקונן-עמוק ⇒ 500 ⇒ עכשיו 404.
  ז. `accept_mass_close` — payload שאינו מילון ⇒ AttributeError ⇒ 500."""
from __future__ import annotations

import json
from dataclasses import replace
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.service import _promise_info_ok, _stored_json, _stored_seq
from tests.conftest import AUTH, OWNER_TOKEN

DEEP = "[" * 5000 + "]" * 5000
JUNK = ("{bad", DEEP, '{"a":1}', "[1,2]", '[{"zz":1}]')


def _api(svc):
    return TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH, raise_server_exceptions=False)


def test_helpers():
    assert _stored_json('[1]') == [1]
    for junk in ("{bad", DEEP, None, 5):
        assert _stored_json(junk) is None
    assert _stored_seq(None) == [] and _stored_seq('{"a":1}') == [] and _stored_seq('["x"]') == ["x"]
    assert _promise_info_ok({"requested": "2026-11-25", "until": "2026-11-22"})
    for bad in ({}, [], {"requested": "x", "until": "2026-11-22"}, {"requested": "2026-11-25"}, None,
                {"requested": 5, "until": "2026-11-22"}):
        assert not _promise_info_ok(bad), bad


def _approved_plan(svc):
    svc.sync()
    cids = [r["customer_id"] for r in svc.db.q(
        "SELECT DISTINCT customer_id FROM invoices WHERE status='open' ORDER BY customer_id")]
    pids = [p for p in (svc.propose_plan(c, 3) for c in cids[:2]) if p]
    assert len(pids) == 2
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=30)).isoformat())
    svc.approve_plan(pids[0])
    return pids


@pytest.mark.parametrize("junk", JUNK)
def test_daily_plan_survives_corrupt_offered_plan(svc, junk):
    pids = _approved_plan(svc)
    p = svc.db.one("SELECT * FROM plans WHERE id=?", (pids[0],))
    svc.db.x("UPDATE conversations SET state='awaiting_plan_reply', offered_plan=? WHERE customer_id=?",
             (junk, p["customer_id"]))
    if not svc.db.one("SELECT 1 FROM conversations WHERE customer_id=?", (p["customer_id"],)):
        svc.db.x("INSERT INTO conversations(customer_id,state,offered_plan,bot_turns,updated_at) "
                 "VALUES(?, 'awaiting_plan_reply', ?, 0, '2026-11-08T10:00:00+02:00')", (p["customer_id"], junk))
    # כל החשבוניות של ההסדר שולמו ⇒ הסריקה מסמנת completed ⇒ _clear_plan_offer
    svc.db.x("UPDATE invoices SET status='paid' WHERE customer_id=?", (p["customer_id"],))
    # הערה: ב-fixture הניסיון לא פעיל ⇒ plan() חוזר לפני _sweep_plans — קוראים לסריקה ישירות (זה מה ש-plan() מריץ)
    svc._sweep_plans()                             # קודם: ValueError/RecursionError/AttributeError
    assert svc.db.one("SELECT status FROM plans WHERE id=?", (pids[0],))["status"] == "completed"
    conv = svc.db.one("SELECT state, offered_plan FROM conversations WHERE customer_id=?", (p["customer_id"],))
    assert conv["offered_plan"] == junk            # פגום ⇒ לא נגעים בשיחה


def test_clear_plan_offer_valid_still_clears(svc):
    pids = _approved_plan(svc)
    p = svc.db.one("SELECT * FROM plans WHERE id=?", (pids[0],))
    sent = [{"n": i["n"], "due": i["due"], "amount_agorot": i["amount_agorot"]} for i in json.loads(p["installments"])]
    svc._mark_plan_offered(p["customer_id"], json.loads(p["installments"]))
    assert json.loads(svc.db.one("SELECT offered_plan FROM conversations WHERE customer_id=?",
                                 (p["customer_id"],))["offered_plan"]) == sent
    svc._clear_plan_offer(p)
    conv = svc.db.one("SELECT state, offered_plan FROM conversations WHERE customer_id=?", (p["customer_id"],))
    assert (conv["state"], conv["offered_plan"]) == ("idle", None)   # ביט-זהה


@pytest.mark.parametrize("junk", JUNK)
def test_mark_plan_offered_overwrites_corrupt(svc, junk):
    pids = _approved_plan(svc)
    p = svc.db.one("SELECT * FROM plans WHERE id=?", (pids[0],))
    svc._mark_plan_offered(p["customer_id"], json.loads(p["installments"]))
    svc.db.x("UPDATE conversations SET offered_plan=? WHERE customer_id=?", (junk, p["customer_id"]))
    svc._mark_plan_offered(p["customer_id"], json.loads(p["installments"]))   # קודם: נפל על junk
    assert svc.db.one("SELECT offered_plan FROM conversations WHERE customer_id=?",
                      (p["customer_id"],))["offered_plan"] != junk


def test_preview_corrupt_payload(svc):
    svc.sync()
    rids = svc.plan()
    api = _api(svc)
    good = api.get(f"/reminders/{rids[1]}/preview")
    assert good.status_code == 200 and good.json()["corrupt"] is False and good.json()["messages"]
    for junk in ("{bad", DEEP, '{"a":1}', '[{"channel":"sms"}]'):
        svc.db.x("UPDATE reminders SET payload=? WHERE id=?", (junk, rids[0]))
        r = api.get(f"/reminders/{rids[0]}/preview")
        assert r.status_code == 200, (junk[:15], r.status_code)
        assert r.json()["corrupt"] is True and r.json()["messages"] == []


@pytest.mark.parametrize("junk", ("{bad", DEEP, '{"a":1}', '[{"x":1}]', "[]"))
def test_approve_plan_corrupt_installments_409_hebrew(svc, junk):
    svc.sync()
    cid = svc.db.one("SELECT customer_id FROM invoices WHERE status='open' ORDER BY customer_id")["customer_id"]
    pid = svc.propose_plan(cid, 3)
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=30)).isoformat())
    svc.db.x("UPDATE plans SET installments=? WHERE id=?", (junk, pid))
    r = _api(svc).post(f"/plans/{pid}/approve", json={})
    assert r.status_code == 409, (junk[:15], r.status_code, r.text[:200])
    assert "פגומים" in r.json()["detail"]
    assert svc.db.one("SELECT status FROM plans WHERE id=?", (pid,))["status"] == "superseded"
    assert svc.db.one("SELECT 1 FROM audit WHERE action='plan_corrupt'")


def test_plan_progress_corrupt_raises_value_error(svc):
    pids = _approved_plan(svc)
    p = dict(svc.db.one("SELECT * FROM plans WHERE id=?", (pids[0],)))
    assert svc.plan_progress(p)["count"] == 3
    p["installments"] = '[{"x":1}]'
    with pytest.raises(ValueError):
        svc.plan_progress(p)


DANA = "050-1234567"


def _promise(svc):
    svc.sync()
    svc.inbound("sms", DANA, "I'll pay on November 25")
    cid = svc.db.one("SELECT id FROM customers WHERE external_id='cl1'")["id"]
    assert svc.db.one("SELECT 1 FROM audit WHERE action='promise_over_limit'")
    return cid


@pytest.mark.parametrize("detail", ('{"customer": %d}', '{"customer": %d, "requested": "x", "until": "2026-11-22"}'))
def test_promise_request_corrupt_detail_409(svc, detail):
    cid = _promise(svc)
    # היומן append-only ⇒ בקשה חדשה (האחרונה גוברת) עם detail פגום
    svc.db.x("INSERT INTO audit(at,actor,action,detail) VALUES('2026-11-08T11:00:00+02:00','system',"
             "'promise_over_limit',?)", (detail % cid,))
    r = _api(svc).post(f"/customers/{cid}/promise-request", json={"approve": True})
    assert r.status_code == 409 and "פגומים" in r.json()["detail"], (r.status_code, r.text[:200])


@pytest.mark.parametrize("junk", ("{bad", DEEP, '{"a":1}'))
def test_promise_decision_survives_corrupt_owner_actions(svc, junk):
    cid = _promise(svc)
    svc.db.x("UPDATE drafts SET owner_actions=? WHERE customer_id=?", (junk, cid))
    r = _api(svc).post(f"/customers/{cid}/promise-request", json={"approve": False})
    assert r.status_code == 200, (r.status_code, r.text[:200])   # קודם: 500 ⇒ rollback ⇒ ההכרעה לא נרשמה
    assert svc.db.one("SELECT 1 FROM audit WHERE action='promise_request_refused'")


def test_moved_landing_deep_detail_404(svc):
    svc.sync()
    from app.service import _sha
    deep = '{"old_code_sha":"%s","x":' % _sha("ZZZZZZ") + "[" * 3000 + "]" * 3000 + "}"
    svc.db.x("INSERT INTO audit(at,actor,action,detail) VALUES('2026-11-08','system','csv_contact_changed',?)", (deep,))
    try:
        svc.landing("ZZZZZZ")
        raise AssertionError("expected KeyError")
    except KeyError:
        pass


def test_accept_mass_close_non_dict_payload(svc):
    svc.sync()
    mid = svc.db.x("INSERT INTO messages(customer_id,direction,channel,body,intent,needs_owner,payload,created_at) "
                   "VALUES(NULL,'in','system','x','api_mass_vanish',1,'[1,2]','2026-11-08T10:00:00+02:00')")
    r = _api(svc).post(f"/sync/mass-vanish/{mid}/accept", json={})
    assert r.status_code != 500, r.text[:200]


@pytest.mark.parametrize("junk", ("[[[", DEEP, '{"a":1}', '[{"x":1}]', "[1,2]"))
def test_sweep_plans_directly_skips_corrupt_installments(svc, junk):
    """חיזוק לבדיקת 602: שם plan() חזר לפני הסריקה (ניסיון לא פעיל ב-fixture) — כאן הסריקה עצמה."""
    pids = _approved_plan(svc)
    svc.db.x("UPDATE plans SET installments=? WHERE id=?", (junk, pids[0]))
    out = svc._sweep_plans()   # לא נופל
    # מנהל 610 (מבקר 395 IIIII): פגום כבר לא «נשאר approved לנצח» — superseded + כרטיס, לא completed/missed בעיוור
    assert svc.db.one("SELECT status FROM plans WHERE id=?", (pids[0],))["status"] == "superseded"
    assert pids[0] in out["corrupt"] and pids[0] not in out["completed"] + out["missed"]
