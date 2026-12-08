"""גבי עיצוב (Grok 8.12, המשך מבקר 382): «איפוס כניסה» ממסך הצוות — POST /team/{id}/reset-login.

לפני: `Users.reset_credentials` קיים רק כ-CLI על השרת — בעל העסק שעובדת שלו איבדה טלפון היה צריך תמיכה
טכנית. אחרי: בעל העסק בלבד, לעובד/ת אחר/ת פעיל/ה; סיסמה זמנית + סוד אימות חדשים מוחזרים פעם אחת (no-store),
הישנים מתים, סשנים נותקו, audit בפסאודונים + התראה רגישה שהמאפס לא סוגר."""

from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from app import totp
from app.main import create_app
from app.secretbox import generate_key
from app.users import Users, temp_password
from tests.conftest import OWNER_TOKEN

PW = "correct-horse-battery-9"


def _login(api, sec, clock, email, pw=PW):
    return api.post("/auth/login", json={"email": email, "password": pw,
                                         "code": totp.code_at(sec, clock().timestamp())})


@pytest.fixture
def team(svc, clock, monkeypatch):
    monkeypatch.setenv("COLLECT_MASTER_KEYS", "k1:" + generate_key())
    u = Users(svc.db, svc.clock)
    own = u.create("owner@biz.example", "בעל העסק", PW)
    stf = u.create("staff@biz.example", "דנה", PW)
    monkeypatch.setenv("REQUIRE_USER_LOGIN", "1")
    api = TestClient(create_app(svc, owner_token=OWNER_TOKEN))
    ho = {"Authorization": "Bearer " + _login(api, own["totp_secret"], clock, "owner@biz.example").json()["token"]}
    hs = {"Authorization": "Bearer " + _login(api, stf["totp_secret"], clock, "staff@biz.example").json()["token"]}
    ids = {r["email"]: r["id"] for r in u.listing()}
    return api, ho, hs, ids, u, stf


def test_temp_password_shape():
    pws = {temp_password() for _ in range(50)}
    assert len(pws) == 50
    for p in pws:
        assert len(p) == 17 and p.count("-") == 2 and not set(p) & set("l1o0i")


def test_staff_cannot_reset(team, svc):
    api, _, hs, ids, *_ = team
    r = api.post(f"/team/{ids['owner@biz.example']}/reset-login", headers=hs)
    assert r.status_code == 403
    assert svc.db.one("SELECT COUNT(*) c FROM audit WHERE action='team_credentials_reset'")["c"] == 0


def test_owner_resets_staff_once(team, svc, clock):
    api, ho, hs, ids, u, stf = team
    sid, oid = ids["staff@biz.example"], ids["owner@biz.example"]
    r = api.post(f"/team/{sid}/reset-login", headers=ho)
    assert r.status_code == 200
    assert r.headers["cache-control"] == "no-store"
    rs = r.json()["reset"]
    assert rs["name"] == "דנה" and rs["email"] == "staff@biz.example"
    assert rs["totp_secret"] != stf["totp_secret"] and rs["otpauth"].startswith("otpauth://")
    assert api.get("/team", headers=hs).status_code == 401          # הסשן של דנה נותק
    clock.now += timedelta(seconds=60)
    assert _login(api, stf["totp_secret"], clock, "staff@biz.example").status_code != 200      # הישנים מתים
    clock.now += timedelta(seconds=60)
    assert _login(api, rs["totp_secret"], clock, "staff@biz.example", rs["password"]).status_code == 200
    a = svc.db.one("SELECT actor, detail FROM audit WHERE action='team_credentials_reset'")
    assert a["actor"] == f"user:{oid}" and "@" not in a["detail"]
    n = [m for m in svc.db.conn.execute(
        "SELECT body, message_id FROM messages WHERE intent='settings_changed' AND needs_owner=1")
        if "אופסו" in m["body"]]
    assert len(n) == 1 and "דנה" in n[0]["body"] and n[0]["message_id"] == f"settings_changed:user:{oid}"
    assert rs["password"] not in n[0]["body"] and rs["totp_secret"] not in n[0]["body"]
    assert "reset" not in api.get("/team", headers=ho).json()          # הפרטים לא נשמרים לקריאה חוזרת


def test_not_self_not_inactive_not_missing(team):
    api, ho, _, ids, *_ = team
    oid, sid = ids["owner@biz.example"], ids["staff@biz.example"]
    r = api.post(f"/team/{oid}/reset-login", headers=ho)
    assert r.status_code == 422 and "את עצמכם" in r.json()["detail"]
    api.post(f"/team/{sid}/deactivate", headers=ho)
    r = api.post(f"/team/{sid}/reset-login", headers=ho)
    assert r.status_code == 422 and "מושבת" in r.json()["detail"]
    assert api.post("/team/9999/reset-login", headers=ho).status_code == 404
