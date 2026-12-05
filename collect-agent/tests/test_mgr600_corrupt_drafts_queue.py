"""מנהל 600 — «הבא (4)» של 599: תור הטיוטות (`GET /conversation/drafts`) לא נופל על נתונים שמורים פגומים.

הממצא: `ConversationInbox.drafts()` פענח `owner_actions` של **כל** השורות ב-comprehension אחד, ו-`_queued_age`
פענח `plans.installments` של טיוטה מאושרת בלי הגנה ⇒ שורה פגומה אחת (DB שנערך ידנית / שחזור חלקי — אותו תרחיש
של 599) ⇒ 500 לכל התור ⇒ בעל העסק לא רואה אף כרטיס לאישור. המצופה: הכרטיס הפגום מוצג עם `corrupt: True`
והוראת בדיקה ידנית; הסדר פגום ⇒ המועד נספר מ-decided_at בלבד; כל השאר תקינים."""
from __future__ import annotations

import json

from fastapi.testclient import TestClient

from app.inbox import ConversationInbox, _stored_dict, _stored_list
from app.main import create_app
from app.ratelimit import RateLimiter
from tests.conftest import AUTH, OWNER_TOKEN

JUNK = ("{not json", "[" * 5000 + "]" * 5000, '{"a":1}', '"str"')


def _seed_two_drafts(svc):
    ConversationInbox(svc, llm=None)   # יוצר את טבלת drafts
    svc.sync()
    cids = [r["id"] for r in svc.db.q("SELECT id FROM customers ORDER BY id")][:2]
    assert len(cids) == 2
    ids = []
    for n, cid in enumerate(cids):
        ids.append(svc.db.x(
            "INSERT INTO drafts(customer_id,channel,intent,body,status,escalate,owner_summary,owner_actions,"
            "created_at) VALUES(?,?,?,?,?,?,?,?,?)",
            (cid, "sms", "question", f"טיוטה {n}", "pending_approval", "normal", "סיכום",
             json.dumps(["לבדוק"], ensure_ascii=False), svc.clock().isoformat())))
    return ids


def test_helpers():
    assert _stored_list(None) == [] and _stored_list("") == [] and _stored_list("[1]") == [1]
    assert all(_stored_list(j) is None for j in JUNK)
    assert _stored_list(5) is None
    assert _stored_dict('{"a":1}') == {"a": 1}
    assert all(_stored_dict(j) == ({"a": 1} if j == '{"a":1}' else {}) for j in JUNK)


def test_drafts_queue_survives_corrupt_owner_actions(svc):
    good, bad = _seed_two_drafts(svc)
    inbox = ConversationInbox(svc, llm=None)
    api = TestClient(create_app(svc, owner_token=OWNER_TOKEN, limiter=RateLimiter(rules={})), headers=AUTH,
                     raise_server_exceptions=False)
    for junk in JUNK:
        svc.db.x("UPDATE drafts SET owner_actions=? WHERE id=?", (junk, bad))
        got = {d["id"]: d for d in inbox.drafts()}
        assert got[bad]["corrupt"] is True and "פגומים" in got[bad]["owner_actions"][0]
        assert got[good]["corrupt"] is False and got[good]["owner_actions"] == ["לבדוק"]
        r = api.get("/conversation/drafts")
        assert r.status_code == 200, (junk[:5], r.text[:200])
        assert {d["id"]: d for d in r.json()}[bad]["corrupt"] is True


def test_queued_age_survives_corrupt_plan(svc):
    good, _ = _seed_two_drafts(svc)
    cid = svc.db.one("SELECT customer_id FROM drafts WHERE id=?", (good,))["customer_id"]
    inv = svc.db.one("SELECT id FROM invoices WHERE customer_id=? LIMIT 1", (cid,))
    pid = svc.db.x("INSERT INTO plans(customer_id,invoice_id,status,installments,created_at) VALUES(?,?,?,?,?)",
                   (cid, inv["id"] if inv else None, "proposed", "[[[", svc.clock().isoformat()))
    svc.db.x("UPDATE drafts SET status='approved', plan_id=?, decided_at=? WHERE id=?",
             (pid, svc.clock().isoformat(), good))
    inbox = ConversationInbox(svc, llm=None)
    for junk in (*JUNK, '[{"due":"zzz"}]', '[{"x":1}]'):
        svc.db.x("UPDATE plans SET installments=? WHERE id=?", (junk, pid))
        d = {x["id"]: x for x in inbox.drafts("approved")}[good]
        assert d["queued_since"] is not None and d["queued_days_left"] == 4, (junk[:5], d)
