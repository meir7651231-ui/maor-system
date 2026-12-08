"""מנהל 703 · מבקר 456 🔴 QQQQQQQQ — «איפוס כניסה» ממסך הצוות לא מאפס בעל עסק.

לפני: בעלים (או סשן גנוב שלו) איפס את הכניסה של הבעלים השני, קיבל את הסיסמה + סוד ה-TOTP שלו, נעל אותו בחוץ,
ונכנס בשמו — וכך גם סגר את ההתראה הרגישה ש«רק בעלים אחר סוגר». אחרי: מהרשת מאפסים רק עובד/ת. בעל עסק — CLI בלבד.
העקיפות: הורדה לעובד ⇒ איפוס ⇒ קידום; השבתה ⇒ הפעלה מחדש (חוזר כעובד) ⇒ איפוס ⇒ קידום — מי שהיה בעלים
ב-OWNER_RESET_DAYS הימים האחרונים חסום גם הוא. והמרוץ: קידום בין הבדיקה לכתיבה (התנאי בתוך ה-UPDATE)."""
import json
from datetime import timedelta

import pytest

from app.users import OWNER_RESET_DAYS
from tests.test_design_382_team_reset_login import PW, _login, team  # noqa: F401


def _owner2(u, role="owner"):
    o2 = u.create("owner2@biz.example", "שותף", PW, role=role)
    return o2, next(r["id"] for r in u.listing() if r["email"] == "owner2@biz.example")


def _resets(svc):
    return svc.db.one("SELECT COUNT(*) c FROM audit WHERE action='team_credentials_reset'")["c"]


def _alerts(svc):
    return [m["body"] for m in svc.db.conn.execute(
        "SELECT body FROM messages WHERE intent='settings_changed' AND needs_owner=1") if "אופסו" in m["body"]]


def test_owner_to_owner_refused_nothing_changes(team, svc, clock):  # noqa: F811
    api, ho, hs, ids, u, stf = team
    o2, oid2 = _owner2(u)
    before = dict(svc.db.one("SELECT pw_hash, totp_secret FROM users WHERE id=?", (oid2,)))
    h2 = {"Authorization": "Bearer " + _login(api, o2["totp_secret"], clock, "owner2@biz.example").json()["token"]}
    r = api.post(f"/team/{oid2}/reset-login", headers=ho)
    assert r.status_code == 422 and "בעל עסק" in r.json()["detail"] and "תמיכה" in r.json()["detail"]
    assert "reset" not in r.json() and "password" not in r.text and "totp_secret" not in r.text
    assert dict(svc.db.one("SELECT pw_hash, totp_secret FROM users WHERE id=?", (oid2,))) == before
    assert api.get("/team", headers=h2).status_code == 200            # הסשן של הבעלים השני לא נותק
    assert _resets(svc) == 0 and _alerts(svc) == []


def test_both_directions(team, svc, clock):  # noqa: F811
    api, ho, hs, ids, u, stf = team
    o2, oid2 = _owner2(u)
    h2 = {"Authorization": "Bearer " + _login(api, o2["totp_secret"], clock, "owner2@biz.example").json()["token"]}
    assert api.post(f"/team/{ids['owner@biz.example']}/reset-login", headers=h2).status_code == 422
    assert api.post(f"/team/{ids['staff@biz.example']}/reset-login", headers=h2).status_code == 200


def test_shared_owner_token_also_refused(team, svc):  # noqa: F811
    api, ho, hs, ids, u, stf = team
    with pytest.raises(ValueError, match="בעל עסק"):
        u.reset_credentials_id(ids["owner@biz.example"], actor="owner")
    assert _resets(svc) == 0


def test_demote_then_reset_refused(team, svc, clock):  # noqa: F811
    api, ho, hs, ids, u, stf = team
    _, oid2 = _owner2(u)
    assert api.post(f"/team/{oid2}/role", headers=ho, json={"role": "staff"}).status_code == 200
    r = api.post(f"/team/{oid2}/reset-login", headers=ho)
    assert r.status_code == 422 and "שבוע" in r.json()["detail"]
    assert _resets(svc) == 0


def test_deactivate_reactivate_then_reset_refused(team, svc, clock):  # noqa: F811
    api, ho, hs, ids, u, stf = team
    _, oid2 = _owner2(u)
    assert api.post(f"/team/{oid2}/deactivate", headers=ho).status_code == 200
    assert api.post(f"/team/{oid2}/reactivate", headers=ho).status_code == 200
    assert svc.db.one("SELECT role FROM users WHERE id=?", (oid2,))["role"] == "staff"
    assert api.post(f"/team/{oid2}/reset-login", headers=ho).status_code == 422
    assert _resets(svc) == 0


def test_window_expires_exactly(team, svc, clock):  # noqa: F811
    api, ho, hs, ids, u, stf = team
    _, oid2 = _owner2(u)
    u.set_role_id(oid2, "staff", actor="cli")
    clock.now += timedelta(days=OWNER_RESET_DAYS) - timedelta(minutes=1)
    with pytest.raises(ValueError, match="שבוע"):
        u.reset_credentials_id(oid2, actor="user:1")
    clock.now += timedelta(minutes=2)
    assert u.reset_credentials_id(oid2, actor="user:1")["password"]


def test_staff_history_not_blocked(team, svc, clock):  # noqa: F811
    """עובד/ת שהושבת/ה והופעל/ה מחדש, או שקודם/ה ואז… לא: רק מי שהיה **בעלים**. השבתת עובד/ת לא חוסמת איפוס."""
    api, ho, hs, ids, u, stf = team
    sid = ids["staff@biz.example"]
    assert api.post(f"/team/{sid}/deactivate", headers=ho).status_code == 200
    row = svc.db.one("SELECT detail FROM audit WHERE action='team_deactivated'")
    assert json.loads(row["detail"])["role"] == "staff"
    assert api.post(f"/team/{sid}/reactivate", headers=ho).status_code == 200
    assert api.post(f"/team/{sid}/reset-login", headers=ho).status_code == 200


def test_other_users_history_not_blocking(team, svc, clock):  # noqa: F811
    api, ho, hs, ids, u, stf = team
    _, oid2 = _owner2(u)
    u.set_role_id(oid2, "staff", actor="cli")                          # השותף ירד — דנה לא קשורה
    assert api.post(f"/team/{ids['staff@biz.example']}/reset-login", headers=ho).status_code == 200


def test_legacy_deactivation_row_without_role_is_safe_side(team, svc, clock):  # noqa: F811
    api, ho, hs, ids, u, stf = team
    sid = ids["staff@biz.example"]
    svc.db.x("INSERT INTO audit(at,actor,action,detail) VALUES(?,?,?,?)",
             (clock().isoformat(timespec="seconds"), "user:1", "team_deactivated", json.dumps({"user": sid})))
    assert api.post(f"/team/{sid}/reset-login", headers=ho).status_code == 422


def test_race_promoted_between_check_and_write(team, svc, clock):  # noqa: F811
    """הקריאה «עובד/ת» ישנה: בין הבדיקה לכתיבה קודם/ה לבעלים ⇒ ה-UPDATE המותנה לא נכתב, בלי audit."""
    api, ho, hs, ids, u, stf = team
    sid = ids["staff@biz.example"]
    before = dict(svc.db.one("SELECT pw_hash, totp_secret FROM users WHERE id=?", (sid,)))
    orig = u._was_owner_recently

    def promote_meanwhile(uid):
        out = orig(uid)
        svc.db.x("UPDATE users SET role='owner' WHERE id=?", (uid,))
        return out
    u._was_owner_recently = promote_meanwhile
    with pytest.raises(ValueError, match="בעל עסק"):
        u.reset_credentials_id(sid, actor="user:1")
    assert dict(svc.db.one("SELECT pw_hash, totp_secret FROM users WHERE id=?", (sid,))) == before
    assert _resets(svc) == 0


def test_cli_still_resets_owner(team, svc, clock):  # noqa: F811
    """מסלול השחזור של בעל העסק (מבקר 382 ZZZZ) נשאר: CLI על השרת."""
    api, ho, hs, ids, u, stf = team
    out = u.reset_credentials("owner@biz.example", "new-password-12345")
    assert out["role"] == "owner" and out["totp_secret"]
    clock.now += timedelta(seconds=60)
    assert _login(api, out["totp_secret"], clock, "owner@biz.example", "new-password-12345").status_code == 200
