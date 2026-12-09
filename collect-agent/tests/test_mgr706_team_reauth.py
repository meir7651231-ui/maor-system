"""מנהל 706 · שורש QQQQQQQQ + RRRRRRRR + SSSSSSSS — סשן גנוב (מחשב פתוח, טוקן שהועתק) ניהל את הצוות: הוריד / השבית
את הבעלים השני, איפס כניסה, קידם. 703–705 חסמו מסלולים; השורש נשאר — טוקן סשן לבדו הספיק.

התיקון: פעולות הכתיבה של «צוות ותפקידים» (תפקיד · השבתה · הפעלה מחדש · איפוס כניסה) דורשות הוכחה **טרייה** של
סיסמה + קוד אימות: כניסה ב-REAUTH_MIN הדקות האחרונות, או POST /auth/reauth. אחרת 403 + `X-Gabi-Reauth: required`
(לא 401 — הסשן תקף, והממשק לא מתנתק). החלון שייך לסשן אחד; הטוקן המשותף (בלי פרטים אישיים, סגור בבטא) פטור."""
import inspect
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from app import restore_guard, totp, wipe
from app.db import token_hash
from app.main import create_app
from app.users import LOCK_MIN, MAX_FAILS, REAUTH_MIN, SESSION_HOURS, Users
from tests.conftest import OWNER_TOKEN
from tests.test_design_382_team_reset_login import PW, _login, team  # noqa: F401

STALE = timedelta(minutes=REAUTH_MIN, seconds=1)


def _sec(u, email):
    return u._secret(u.db.one("SELECT * FROM users WHERE email=?", (email,)))


def _code(u, clock, email="owner@biz.example"):
    return totp.code_at(_sec(u, email), clock().timestamp())


def _reauth(api, h, u, clock, pw=PW, code=None):
    return api.post("/auth/reauth", headers=h, json={"password": pw, "code": code or _code(u, clock)})


def _snap(svc):
    """כל מה שפעולת צוות יכולה לשנות: משתמשים, סשנים, יומן הצוות, התראות רגישות."""
    return (
        [tuple(r) for r in svc.db.q("SELECT id, role, active, pw_hash, totp_secret, creds_by FROM users ORDER BY id")],
        svc.db.one("SELECT COUNT(*) c FROM sessions")["c"],
        svc.db.one("SELECT COUNT(*) c FROM audit WHERE action LIKE 'team_%'")["c"],
        svc.db.one("SELECT COUNT(*) c FROM messages WHERE intent='settings_changed'")["c"],
    )


def _acts(ids, off_id):
    sid = ids["staff@biz.example"]
    return [("role", f"/team/{sid}/role", {"role": "owner"}),
            ("role", f"/team/{sid}/role", {"role": "staff"}),
            ("deactivate", f"/team/{sid}/deactivate", None),
            ("reactivate", f"/team/{off_id}/reactivate", None),
            ("reset-login", f"/team/{sid}/reset-login", None)]


def test_stale_session_refused_on_every_team_write(team, svc, clock):  # noqa: F811
    api, ho, _, ids, u, _ = team
    off = u.create("off@biz.example", "רון", PW, role="staff")
    off_id = u.db.one("SELECT id FROM users WHERE email='off@biz.example'")["id"]
    u.deactivate_id(off_id, actor="cli")
    assert off["totp_secret"]
    clock.now += STALE
    before = _snap(svc)
    for name, path, body in _acts(ids, off_id):
        r = api.post(path, headers=ho, json=body) if body else api.post(path, headers=ho)
        assert r.status_code == 403, (path, r.status_code, r.text)
        assert r.headers["x-gabi-reauth"] == "required"
        assert "סיסמה" in r.json()["detail"] and "קוד" in r.json()["detail"]
        assert "password" not in r.text and "totp_secret" not in r.text
        last = svc.db.one("SELECT action, detail FROM audit ORDER BY id DESC LIMIT 1")
        assert last["action"] == "reauth_required" and name in last["detail"]
    assert _snap(svc) == before
    assert api.get("/team", headers=ho).status_code == 200      # קריאה לא דורשת אישור
    assert api.get("/auth/me", headers=ho).status_code == 200   # והסשן עצמו חי — לא 401


def test_reauth_opens_window_and_it_expires(team, svc, clock):  # noqa: F811
    api, ho, _, ids, u, _ = team
    sid = ids["staff@biz.example"]
    clock.now += STALE
    assert api.post(f"/team/{sid}/role", headers=ho, json={"role": "owner"}).status_code == 403
    n_sessions = svc.db.one("SELECT COUNT(*) c FROM sessions")["c"]
    exp = svc.db.one("SELECT expires_at FROM sessions WHERE token_hash=?",
                     (token_hash(ho["Authorization"][7:]),))["expires_at"]
    r = _reauth(api, ho, u, clock)
    assert r.status_code == 200 and r.json() == {"ok": True, "minutes": REAUTH_MIN}
    assert svc.db.one("SELECT COUNT(*) c FROM sessions")["c"] == n_sessions          # לא נוצר סשן
    assert svc.db.one("SELECT expires_at FROM sessions WHERE token_hash=?",
                      (token_hash(ho["Authorization"][7:]),))["expires_at"] == exp    # והתוקף לא הוארך
    assert svc.db.one("SELECT COUNT(*) c FROM audit WHERE action='reauth'")["c"] == 1
    assert api.post(f"/team/{sid}/role", headers=ho, json={"role": "owner"}).status_code == 200
    clock.now += timedelta(minutes=REAUTH_MIN) - timedelta(seconds=2)
    assert api.post(f"/team/{sid}/role", headers=ho, json={"role": "staff"}).status_code == 200   # עדיין בחלון
    clock.now += timedelta(seconds=3)
    assert api.post(f"/team/{sid}/role", headers=ho, json={"role": "owner"}).status_code == 403   # החלון נסגר


def test_window_belongs_to_one_session(team, svc, clock):  # noqa: F811
    """הטוקן הגנוב (הסשן הישן) לא מרוויח מכך שהבעלים האמיתי נכנס / אישר מחדש במכשיר אחר."""
    api, stolen, _, ids, u, _ = team
    sid = ids["staff@biz.example"]
    clock.now += STALE
    r = _login(api, _sec(u, "owner@biz.example"), clock, "owner@biz.example")
    real = {"Authorization": "Bearer " + r.json()["token"]}
    assert api.post(f"/team/{sid}/deactivate", headers=stolen).status_code == 403
    clock.now += timedelta(seconds=31)
    assert _reauth(api, real, u, clock).status_code == 200
    assert api.post(f"/team/{sid}/deactivate", headers=stolen).status_code == 403
    assert api.post(f"/team/{sid}/deactivate", headers=real).status_code == 200


@pytest.mark.parametrize("bad", ["password", "code", "reused_code", "other_user_code"])
def test_wrong_proof_is_403_not_401_and_opens_nothing(team, svc, clock, bad):  # noqa: F811
    api, ho, _, ids, u, _ = team
    sid = ids["staff@biz.example"]
    if bad == "reused_code":
        code = _code(u, clock)          # אותו counter של הכניסה — כבר נוצל
        clock.now += timedelta(seconds=1)
    else:
        clock.now += STALE
        code = {"password": _code(u, clock), "code": "000000",
                "other_user_code": _code(u, clock, "staff@biz.example")}[bad]
    r = _reauth(api, ho, u, clock, pw="wrong-password-123" if bad == "password" else PW, code=code)
    assert r.status_code == 403 and "x-gabi-reauth" not in r.headers
    assert "שגויים" in r.json()["detail"]
    assert svc.db.one("SELECT COUNT(*) c FROM audit WHERE action='reauth_failed'")["c"] == 1
    assert svc.db.one("SELECT COUNT(*) c FROM audit WHERE action='reauth'")["c"] == 0
    clock.now += STALE                   # גם אם היה חלון מהכניסה — עכשיו בוודאות אין
    assert api.post(f"/team/{sid}/deactivate", headers=ho).status_code == 403
    assert api.get("/auth/me", headers=ho).status_code == 200


def test_guessing_locks_like_login(team, svc, clock):  # noqa: F811
    api, ho, _, ids, u, _ = team
    clock.now += STALE
    for _ in range(MAX_FAILS):
        assert _reauth(api, ho, u, clock, code="000000").status_code in (403, 429)
    r = _reauth(api, ho, u, clock)       # פרטים נכונים, אבל ננעל
    assert r.status_code == 429 and int(r.headers["retry-after"]) > 0
    assert not u.fresh(ho["Authorization"][7:])
    clock.now += timedelta(minutes=LOCK_MIN, seconds=31)
    assert _reauth(api, ho, u, clock).status_code == 200


def test_staff_gets_owner_only_refusal_without_reauth_hint(team, svc, clock):  # noqa: F811
    api, _, hs, ids, u, _ = team
    clock.now += STALE
    r = api.post(f"/team/{ids['owner@biz.example']}/deactivate", headers=hs)
    assert r.status_code == 403 and "x-gabi-reauth" not in r.headers
    assert api.post("/auth/reauth", headers=hs, json={
        "password": PW, "code": _code(u, clock, "staff@biz.example")}).status_code == 200   # מותר, אבל לא מקנה תפקיד
    assert api.post(f"/team/{ids['owner@biz.example']}/deactivate", headers=hs).status_code == 403


def test_reauth_needs_a_session(team, svc, clock):  # noqa: F811
    api, ho, _, _, u, _ = team
    assert api.post("/auth/reauth", json={"password": PW, "code": "123456"}).status_code == 401
    assert api.post("/auth/reauth", headers={"Authorization": "Bearer nope"},
                    json={"password": PW, "code": "123456"}).status_code == 401
    assert api.post("/auth/reauth", headers=ho, json={"password": PW}).status_code == 422
    assert u.reauth("nope", PW, "123456") is False


def test_shared_token_exempt_and_has_no_reauth(svc, clock):
    """הטוקן המשותף (דמו / תאימות לאחור; סגור ב-REQUIRE_USER_LOGIN=1): אין לו סיסמה אישית ⇒ פטור, ו-reauth ⇒ 422."""
    u = Users(svc.db, svc.clock)
    u.create("owner@biz.example", "בעל העסק", PW)
    u.create("staff@biz.example", "דנה", PW)
    api = TestClient(create_app(svc, owner_token=OWNER_TOKEN))
    h = {"Authorization": "Bearer " + OWNER_TOKEN}
    sid = u.db.one("SELECT id FROM users WHERE email='staff@biz.example'")["id"]
    clock.now += timedelta(days=3)
    assert api.post(f"/team/{sid}/role", headers=h, json={"role": "owner"}).status_code == 200
    assert api.post("/auth/reauth", headers=h, json={"password": PW, "code": "123456"}).status_code == 422


def test_fresh_rows_die_with_the_session(team, svc, clock):  # noqa: F811
    api, ho, hs, ids, u, _ = team
    tok = ho["Authorization"][7:]
    rows = lambda: {r["token_hash"] for r in svc.db.q("SELECT token_hash FROM session_fresh")}  # noqa: E731
    assert token_hash(tok) in rows() and u.fresh(tok)
    api.post("/auth/logout", headers=ho)
    assert token_hash(tok) not in rows() and not u.fresh(tok)
    # סשן שנמחק בלי logout (השבתה) ⇒ השורה מתנקה בכניסה הבאה; שורה שפגה ⇒ גם
    stok = hs["Authorization"][7:]
    u.deactivate_id(ids["staff@biz.example"], actor="cli")
    assert token_hash(stok) in rows() and not u.fresh(stok)
    clock.now += timedelta(hours=SESSION_HOURS + 1)
    r = _login(api, _sec(u, "owner@biz.example"), clock, "owner@biz.example")
    assert rows() == {token_hash(r.json()["token"])}


def test_corrupt_until_is_not_fresh(team, svc, clock):  # noqa: F811
    _, ho, _, _, u, _ = team
    tok = ho["Authorization"][7:]
    svc.db.x("UPDATE session_fresh SET until='garbage' WHERE token_hash=?", (token_hash(tok),))
    assert u.fresh(tok) is False
    svc.db.x("DELETE FROM session_fresh")
    assert u.fresh(tok) is False


def test_restore_and_wipe_cover_the_table(team, svc):  # noqa: F811
    assert "session_fresh" in wipe._TABLES and wipe._TABLES.index("session_fresh") < wipe._TABLES.index("users")
    with svc.db.lock:
        restore_guard.sessions_clear(svc.db.conn)
        svc.db.conn.commit()
    assert svc.db.one("SELECT COUNT(*) c FROM session_fresh")["c"] == 0
    assert svc.db.one("SELECT COUNT(*) c FROM sessions")["c"] == 0


def test_source_guard_every_team_write_is_gated():
    """מגן-מקור: כל POST /team/* קורא ל-_fresh_auth מיד אחרי _owner_only — endpoint חדש בלי השער נכשל כאן."""
    src = inspect.getsource(create_app)
    blocks = src.split('@app.post("/team/')[1:]
    assert len(blocks) >= 4
    for b in blocks:
        head = b.split("@app.", 1)[0]
        assert "_owner_only(request" in head and "_fresh_auth(request)" in head, head[:80]
        assert head.index("_owner_only(request") < head.index("_fresh_auth(request)")
    assert '@app.get("/team"' in src and "_fresh_auth" not in src.split('@app.get("/team"')[1].split("@app.")[0]
