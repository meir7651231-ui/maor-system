"""מנהל 601 — «הבא (3)» של 600: `json_extract` של SQLite על `audit.detail` פגום.

הממצא: SQLite זורק `malformed JSON` (OperationalError) על **כל השאילתה** כש-`json_extract` נתקל בשורה שאינה
JSON תקין — גם אם היא לא הייתה עוברת את שאר התנאים. ~25 שאילתות סינון על `audit.detail` (הסרה בירושה, כרטיס
הלקוח, יומן ההבטחות, «עבר ללקוח אחר»…). שורת audit פגומה אחת (DB שנערך ידנית / שחזור חלקי — התרחיש של 599–600)
עם action תואם ⇒ 500 בלוח הבקרה (`/dashboard`) ו**עצירת ריצת השליחה כולה** (`dispatch` ⇒ `_customer_block`).
המצופה: השורה הפגומה פשוט לא נחשבת (כאילו אין התאמה); כל השאר עובד."""
from __future__ import annotations

import json
import re
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import create_app
from app.ratelimit import RateLimiter
from tests.conftest import AUTH, OWNER_TOKEN

JUNK = ("{not json", "[" * 5000 + "]" * 5000, "")
ACTIONS = ("opt_out", "csv_contact_changed", "inherited_optout_lifted", "csv_contact_changed_in_plan",
           "promise_requested", "owner_message_done", "paid_claim_resolved")


def _poison(svc, junk):
    for a in ACTIONS:
        svc.db.x("INSERT INTO audit(at,actor,action,detail) VALUES(?,?,?,?)",
                 (svc.clock().isoformat(), "system", a, junk))


def test_inherited_optout_and_dashboard_survive_corrupt_detail(svc):
    svc.sync()
    cid = svc.db.one("SELECT id FROM customers ORDER BY id LIMIT 1")["id"]
    svc.db.x("UPDATE customers SET opted_out=1 WHERE id=?", (cid,))
    api = TestClient(create_app(svc, owner_token=OWNER_TOKEN, limiter=RateLimiter(rules={})), headers=AUTH,
                     raise_server_exceptions=False)
    for junk in JUNK:
        _poison(svc, junk)
        assert svc._inherited_optout(cid) is False
        assert svc._customer_block(cid) == "opted_out"     # עדיין חסום (שמרני) — רק בלי קריסה
        assert svc.moved_away_open(cid) == []
        svc.dashboard("list")
        r = api.get("/dashboard")
        assert r.status_code == 200, (junk[:5], r.text[:200])


def test_dispatch_survives_corrupt_detail(svc):
    svc.sync()
    cid = svc.db.one("SELECT id FROM customers ORDER BY id LIMIT 1")["id"]
    svc.db.x("UPDATE customers SET opted_out=1 WHERE id=?", (cid,))
    _poison(svc, "{not json")
    assert svc._customer_blocks()[cid] == "opted_out"   # המסלול של dispatch/לוח הבקרה
    svc.dispatch()   # לא זורק


def test_valid_detail_still_matches(svc):
    """הגרסה החסינה לא משנה התאמה של שורה תקינה: הסרה בירושה עדיין מזוהה."""
    svc.sync()
    a, b = [r["id"] for r in svc.db.q("SELECT id FROM customers ORDER BY id LIMIT 2")]
    svc.db.x("UPDATE customers SET opted_out=1 WHERE id=?", (b,))
    _poison(svc, "{not json")
    svc.audit("system", "csv_contact_changed", {"invoice": 1, "from": a, "to": b})
    assert svc._inherited_optout(b) is True
    svc.audit("system", "opt_out", {"customer": b})
    assert svc._inherited_optout(b) is False


def test_source_guard_no_raw_json_extract_on_audit_detail():
    """הגנת-מקור: כל json_extract על detail עובר דרך json_valid (CASE) — לא json_extract(detail, ישיר."""
    app = Path(__file__).resolve().parents[1] / "app"
    bad = []
    for f in app.glob("*.py"):
        for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            if re.search(r"json_extract\(\s*(?:a\.)?detail\s*,", line):
                bad.append(f"{f.name}:{n}")
    assert not bad, bad


def _conv(svc, cid, offered):
    svc.db.x("INSERT INTO conversations(customer_id,state,offered_plan,bot_turns,updated_at) VALUES(?,?,?,?,?) "
             "ON CONFLICT(customer_id) DO UPDATE SET offered_plan=excluded.offered_plan, state=excluded.state",
             (cid, "awaiting_plan_reply", offered, 1, svc.clock().isoformat()))


def test_inbound_reply_survives_corrupt_offered_plan(svc):
    """offered_plan פגום ⇒ תשובת הלקוח מטופלת (offered=()) ולא נופלת; offered_plan תקין עדיין נקרא."""
    from app.inbox import ConversationInbox
    svc.sync()
    inbox = ConversationInbox(svc, llm=None)
    cust = svc.db.one("SELECT * FROM customers ORDER BY id LIMIT 1")
    _conv(svc, cust["id"], json.dumps([{"n": 1, "due": "2026-11-01", "amount_agorot": 5000}]))
    assert len(inbox._context(cust, "sms").offered_plan) == 1
    for junk in ("{not json", "[" * 5000 + "]" * 5000, '{"a":1}', '[{"n":1}]', '[{"n":1,"due":"zz","amount_agorot":1}]',
                 '["x"]'):
        _conv(svc, cust["id"], junk)
        assert inbox._context(cust, "sms").offered_plan == (), junk[:12]
        inbox.handle_customer(cust, "sms", "כן")   # לא זורק


def test_released_nobody_warning_survives_corrupt_payload(svc):
    from app.inbox import ConversationInbox
    svc.sync()
    inbox = ConversationInbox(svc, llm=None)
    cid = svc.db.one("SELECT id FROM customers ORDER BY id LIMIT 1")["id"]
    for junk in ('["released_nobody"]', "[" * 5000 + "released_nobody" + "]" * 5000, "{released_nobody"):
        svc.db.x("INSERT INTO messages(customer_id,direction,channel,body,intent,needs_owner,payload,created_at) "
                 "VALUES(?,?,?,?,?,0,?,?)", (cid, "system", "owner", "x", inbox.SHARED_URGENT, junk,
                                             svc.clock().isoformat()))
        assert inbox.released_nobody_warning(cid) is None
