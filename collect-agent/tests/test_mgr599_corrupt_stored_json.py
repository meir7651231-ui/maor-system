"""מנהל 599 — «הבא (6)+(3)» של 598: נתונים שמורים פגומים לא מפילים את לוח הבקרה.

הממצא: `GET /reminders` ו-`GET /plans` מפענחים `payload`/`installments` של **כל** השורות ב-list comprehension אחד ⇒
שורה אחת פגומה (DB שנערך ידנית / שחזור חלקי / כתיבה שנקטעה) ⇒ 500 לכל הרשימה ⇒ בעל העסק לא רואה אף תזכורת
או הסדר. המצופה: השורה הפגומה מוצגת עם `corrupt: True` וברירת מחדל ריקה, כל השאר תקינות.
וגם (3) ⚪ `Users.actor()` על `expires_at` פגום זרק `ValueError` ⇒ 500 בכל בקשה עם הטוקן; המצופה: None (לא מחובר)."""
from __future__ import annotations

from dataclasses import replace
from datetime import timedelta

from fastapi.testclient import TestClient

from app.main import create_app
from app.ratelimit import RateLimiter
from tests.conftest import AUTH, OWNER_TOKEN

PW = "סיסמה-ארוכה-וחזקה-599!"


def _api(svc):
    return TestClient(create_app(svc, owner_token=OWNER_TOKEN, limiter=RateLimiter(rules={})), headers=AUTH,
                      raise_server_exceptions=False)


def test_reminders_list_survives_corrupt_payload(svc, fake_gi):
    api = _api(svc)
    api.post("/sync")
    api.post("/plan")
    rows = svc.db.q("SELECT id FROM reminders ORDER BY id")
    assert len(rows) >= 2
    bad = rows[0]["id"]
    for junk in ("{not json", "[" * 5000 + "]" * 5000, '{"a":1}'):
        svc.db.x("UPDATE reminders SET payload=? WHERE id=?", (junk, bad))
        r = api.get("/reminders")
        assert r.status_code == 200, r.text[:200]
        got = {x["id"]: x for x in r.json()}
        assert got[bad]["corrupt"] is True and got[bad]["payload"] == []
        assert all(not x.get("corrupt") and isinstance(x["payload"], list) and x["payload"]
                   for i, x in got.items() if i != bad)


def test_plans_list_survives_corrupt_installments(svc):
    svc.sync()
    cids = [r["customer_id"] for r in svc.db.q(
        "SELECT DISTINCT customer_id FROM invoices WHERE status='open' ORDER BY customer_id")]
    pids = [svc.propose_plan(c, 3) for c in cids[:2]]
    pids = [p for p in pids if p]
    assert len(pids) == 2
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=30)).isoformat())
    svc.approve_plan(pids[0])
    for junk in ("[[[", "[" * 5000 + "]" * 5000, '[{"x":1}]'):
        svc.db.x("UPDATE plans SET installments=? WHERE id=?", (junk, pids[0]))
        r = _api(svc).get("/plans")
        assert r.status_code == 200, (junk[:5], r.text[:200])
        got = {x["id"]: x for x in r.json()}
        assert got[pids[0]]["corrupt"] is True and got[pids[0]]["installments"] == []
        assert not got[pids[1]].get("corrupt") and len(got[pids[1]]["installments"]) == 3


def test_actor_bad_expires_at_is_logged_out(svc):
    from app.users import Users, token_hash
    u = Users(svc.db, svc.clock)
    u.create("owner@s.example", "בעלים", PW)
    uid = svc.db.one("SELECT id FROM users WHERE email='owner@s.example'")["id"]
    tok = "t" * 43
    svc.db.x("INSERT INTO sessions(token_hash,user_id,expires_at) VALUES(?,?,?)", (token_hash(tok), uid, "garbage"))
    assert u.actor(tok) is None
    assert u.whoami(tok) is None and u.is_owner(tok) is False
    r = _api(svc).get("/reminders", headers={"Authorization": "Bearer " + tok})
    assert r.status_code in (401, 403), r.status_code
