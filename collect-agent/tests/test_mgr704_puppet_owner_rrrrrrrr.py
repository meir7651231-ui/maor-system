"""מנהל 704 · מבקר 457 🔴 RRRRRRRR — «בעלים-בובה»: איפוס עובד/ת ⇒ קידום לבעלים ⇒ כניסה בשמו/ה ⇒ סגירת ההתראות.

לפני: סשן גנוב של בעלים A איפס עובדת (מותר מאז 703), קיבל סיסמה + TOTP, קידם אותה לבעלים, נכנס בשמה וסגר את שתי
ההתראות הרגישות — `_self_dismiss_blocked` חסם רק את מי ש**יצר** את ההתראה. הבעלים האמיתי B לא ראה כלום.
אחרי, שתי שכבות: (1) מהמסך לא מקדמים לבעלים מי שהכניסה שלו/ה אופסה ב-OWNER_RESET_DAYS הימים האחרונים (CLI — כן);
(2) התראה של A נסגרת רק בידי בעל עסק **בלתי תלוי** ב-A — לא מי ש-A איפס / קידם (כולל שרשרת), ולא מי שעשה את A —
כל עוד יש בעלים בלתי תלוי פעיל (עסק שכל הבעלים שלו קשורים לא ננעל)."""
from datetime import timedelta

import pytest

from app.users import OWNER_RESET_DAYS, team_made
from tests.test_design_382_team_reset_login import PW, _login, team  # noqa: F401


def _open(svc):
    return [r["id"] for r in svc.db.q("SELECT id FROM messages WHERE intent='settings_changed' AND needs_owner=1")]


def _hdr(api, clock, email, secret, pw=PW):
    r = _login(api, secret, clock, email, pw=pw)
    assert r.status_code == 200, r.text
    return {"Authorization": "Bearer " + r.json()["token"]}


def _owner2(api, clock, u):
    o2 = u.create("owner2@biz.example", "שותף", PW, role="owner")
    return _hdr(api, clock, "owner2@biz.example", o2["totp_secret"])


def _uid(u, email):
    return next(r["id"] for r in u.listing() if r["email"] == email)


def _refusals(svc, reason="self_dismiss"):
    return svc.db.one("SELECT COUNT(*) c FROM audit WHERE action='owner_message_done_refused' AND detail LIKE ?",
                      (f'%"{reason}"%',))["c"]


# ---------- שכבה 1: איפוס ⇒ קידום חסום מהמסך ----------

def test_promote_after_reset_refused_nothing_changes(team, svc, clock):  # noqa: F811
    api, ho, hs, ids, u, stf = team
    sid = ids["staff@biz.example"]
    assert api.post(f"/team/{sid}/reset-login", headers=ho).status_code == 200
    n_alerts, n_audit = len(_open(svc)), svc.db.one("SELECT COUNT(*) c FROM audit")["c"]
    r = api.post(f"/team/{sid}/role", headers=ho, json={"role": "owner"})
    assert r.status_code == 422 and "אופסה" in r.json()["detail"] and "תמיכה" in r.json()["detail"]
    assert svc.db.one("SELECT role FROM users WHERE id=?", (sid,))["role"] == "staff"
    assert len(_open(svc)) == n_alerts and svc.db.one("SELECT COUNT(*) c FROM audit")["c"] == n_audit


def test_promote_window_expires_exactly(team, svc, clock):  # noqa: F811
    api, ho, hs, ids, u, stf = team
    sid = ids["staff@biz.example"]
    api.post(f"/team/{sid}/reset-login", headers=ho)
    clock.now += timedelta(days=OWNER_RESET_DAYS) - timedelta(seconds=1)
    with pytest.raises(ValueError, match="אופסה"):
        u.set_role_id(sid, "owner", actor=f"user:{ids['owner@biz.example']}")
    clock.now += timedelta(seconds=2)
    assert u.set_role_id(sid, "owner", actor=f"user:{ids['owner@biz.example']}")["to"] == "owner"


def test_shared_token_promote_also_refused_cli_allowed(team, svc):  # noqa: F811
    api, ho, hs, ids, u, stf = team
    sid = ids["staff@biz.example"]
    api.post(f"/team/{sid}/reset-login", headers=ho)
    with pytest.raises(ValueError, match="אופסה"):
        u.set_role_id(sid, "owner", actor="owner")
    u.set_role("staff@biz.example", "owner")                         # ה-CLI על השרת — מסלול התמיכה
    assert svc.db.one("SELECT role FROM users WHERE id=?", (sid,))["role"] == "owner"


def test_cli_reset_also_blocks_web_promote(team, svc):  # noqa: F811
    api, ho, hs, ids, u, stf = team
    u.reset_credentials("staff@biz.example", PW + "x")
    assert api.post(f"/team/{ids['staff@biz.example']}/role", headers=ho, json={"role": "owner"}).status_code == 422


def test_promote_without_reset_and_other_persons_reset_ok(team, svc, clock):  # noqa: F811
    api, ho, hs, ids, u, stf = team
    u.create("staff2@biz.example", "רון", PW)
    api.post(f"/team/{ids['staff@biz.example']}/reset-login", headers=ho)
    r = api.post(f"/team/{_uid(u, 'staff2@biz.example')}/role", headers=ho, json={"role": "owner"})
    assert r.status_code == 200


def test_demote_and_same_role_not_blocked_after_reset(team, svc):  # noqa: F811
    api, ho, hs, ids, u, stf = team
    sid = ids["staff@biz.example"]
    api.post(f"/team/{sid}/reset-login", headers=ho)
    assert api.post(f"/team/{sid}/role", headers=ho, json={"role": "staff"}).status_code == 200


# ---------- שכבה 2: בובה לא סוגרת את ההתראות של מי שעשה אותה ----------

def _puppet_via_cli(api, ho, ids, u, clock):
    """שכבה 1 עקופה (קידום דרך ה-CLI / מרוץ): A איפס מהמסך, והעובדת בכל זאת בעלים. מחזיר כותרת של הבובה."""
    sid = ids["staff@biz.example"]
    rs = api.post(f"/team/{sid}/reset-login", headers=ho).json()["reset"]
    u.set_role("staff@biz.example", "owner", actor=f"user:{ids['owner@biz.example']}")
    return _hdr(api, clock, "staff@biz.example", rs["totp_secret"], pw=rs["password"])


def test_puppet_cannot_close_makers_alert_real_owner_can(team, svc, clock):  # noqa: F811
    api, ho, hs, ids, u, stf = team
    h2 = _owner2(api, clock, u)
    hp = _puppet_via_cli(api, ho, ids, u, clock)
    (mid,) = _open(svc)
    r = api.post(f"/owner/inbox/{mid}/done", headers=hp)
    assert r.status_code in (403, 409, 422) and _open(svc) == [mid] and _refusals(svc) == 1
    assert api.post(f"/owner/inbox/{mid}/done", headers=ho).status_code in (403, 409, 422)   # A עצמו — כמו קודם
    assert api.post(f"/owner/inbox/{mid}/done", headers=h2).status_code == 200 and _open(svc) == []


def test_promoted_only_also_cannot_close(team, svc, clock):  # noqa: F811
    """קידום בלי איפוס: המקודמת היא צד מעוניין — כשיש בעלים בלתי תלוי, הוא סוגר."""
    api, ho, hs, ids, u, stf = team
    h2 = _owner2(api, clock, u)
    assert api.post(f"/team/{ids['staff@biz.example']}/role", headers=ho, json={"role": "owner"}).status_code == 200
    (mid,) = _open(svc)
    assert api.post(f"/owner/inbox/{mid}/done", headers=hs).status_code in (403, 409, 422)
    assert api.post(f"/owner/inbox/{mid}/done", headers=h2).status_code == 200


def test_no_independent_owner_no_lockout(team, svc, clock):  # noqa: F811
    """עסק עם A + מי ש-A קידם בלבד: אין עד בלתי תלוי ⇒ המקודמת סוגרת (לא ננעל לנצח)."""
    api, ho, hs, ids, u, stf = team
    api.post(f"/team/{ids['staff@biz.example']}/role", headers=ho, json={"role": "owner"})
    (mid,) = _open(svc)
    assert api.post(f"/owner/inbox/{mid}/done", headers=hs).status_code == 200


def test_inactive_independent_owner_does_not_count(team, svc, clock):  # noqa: F811
    api, ho, hs, ids, u, stf = team
    u.create("owner2@biz.example", "שותף", PW, role="owner")
    u.deactivate("owner2@biz.example")
    api.post(f"/team/{ids['staff@biz.example']}/role", headers=ho, json={"role": "owner"})
    mid = _open(svc)[-1]
    assert api.post(f"/owner/inbox/{mid}/done", headers=hs).status_code == 200


def test_chain_puppet_of_puppet(team, svc, clock):  # noqa: F811
    """A עושה את X, X מאפס + מקדם את Y ⇒ Y לא סוגר את ההתראות של A."""
    api, ho, hs, ids, u, stf = team
    h2 = _owner2(api, clock, u)
    y = u.create("y@biz.example", "יעל", PW)
    hx = _puppet_via_cli(api, ho, ids, u, clock)
    yid = _uid(u, "y@biz.example")
    assert api.post(f"/team/{yid}/role", headers=hx, json={"role": "owner"}).status_code == 200
    hy = _hdr(api, clock, "y@biz.example", y["totp_secret"])
    a_alert = _open(svc)[0]                                           # «פרטי הכניסה של דנה אופסו» — של A
    assert api.post(f"/owner/inbox/{a_alert}/done", headers=hy).status_code in (403, 409, 422)
    assert team_made(svc.db, ids["owner@biz.example"], clock.now - timedelta(days=1)) == \
        {ids["staff@biz.example"], yid}
    assert api.post(f"/owner/inbox/{a_alert}/done", headers=h2).status_code == 200


def test_reverse_maker_cannot_close_puppets_alert(team, svc, clock):  # noqa: F811
    """ההתראה על מה שהבובה עשתה: A (שעשה אותה) לא סוגר — רק הבעלים הבלתי תלוי."""
    api, ho, hs, ids, u, stf = team
    h2 = _owner2(api, clock, u)
    u.create("y@biz.example", "יעל", PW)
    hx = _puppet_via_cli(api, ho, ids, u, clock)
    api.post(f"/team/{_uid(u, 'y@biz.example')}/deactivate", headers=hx)
    mid = _open(svc)[-1]                                              # «עובד הושבת על ידי דנה»
    assert api.post(f"/owner/inbox/{mid}/done", headers=ho).status_code in (403, 409, 422)
    assert api.post(f"/owner/inbox/{mid}/done", headers=h2).status_code == 200


def test_puppet_does_not_age_out_against_open_alert(team, svc, clock):  # noqa: F811
    """החלון נמדד מול ההתראה, לא מול «עכשיו»: אחרי חודש הבובה עדיין לא סוגרת את ההתראה שנוצרה באיפוס."""
    api, ho, hs, ids, u, stf = team
    _owner2(api, clock, u)
    _puppet_via_cli(api, ho, ids, u, clock)
    (mid,) = _open(svc)
    clock.now += timedelta(days=30)
    with pytest.raises(ValueError, match="איפס או קידם"):
        svc.owner_message_done(mid, actor=f"user:{ids['staff@biz.example']}")
    assert _open(svc) == [mid]


def test_old_link_does_not_block_new_alert(team, svc, clock):  # noqa: F811
    """A קידם את דנה לפני חודש (שותפה אמיתית). התראה חדשה של A ⇒ דנה סוגרת, גם כשיש בעלים שלישי."""
    api, ho, hs, ids, u, stf = team
    _owner2(api, clock, u)
    api.post(f"/team/{ids['staff@biz.example']}/role", headers=ho, json={"role": "owner"})
    clock.now += timedelta(days=OWNER_RESET_DAYS + 1)
    svc.notify_owner_sensitive("בדיקה: הגדרה רגישה שונתה", f"user:{ids['owner@biz.example']}")
    mid = _open(svc)[-1]
    assert svc.owner_message_done(mid, actor=f"user:{ids['staff@biz.example']}")["done"] is True


def test_unrelated_owner_and_shared_token_unchanged(team, svc, clock):  # noqa: F811
    api, ho, hs, ids, u, stf = team
    h2 = _owner2(api, clock, u)
    api.post(f"/team/{ids['staff@biz.example']}/reset-login", headers=ho)
    api.post(f"/team/{ids['staff@biz.example']}/deactivate", headers=ho)
    a, b = _open(svc)
    assert api.post(f"/owner/inbox/{a}/done", headers=h2).status_code == 200
    assert svc.owner_message_done(b, actor="owner")["done"] is True   # הטוקן המשותף = בעל העסק עצמו


def test_bad_created_at_fails_closed(team, svc, clock):  # noqa: F811
    api, ho, hs, ids, u, stf = team
    _owner2(api, clock, u)
    _puppet_via_cli(api, ho, ids, u, clock)
    (mid,) = _open(svc)
    svc.db.x("UPDATE messages SET created_at='לא תאריך' WHERE id=?", (mid,))
    with pytest.raises(ValueError):
        svc.owner_message_done(mid, actor=f"user:{ids['staff@biz.example']}")


def test_team_made_ignores_other_actors_and_demotions(team, svc, clock):  # noqa: F811
    api, ho, hs, ids, u, stf = team
    oid, sid = ids["owner@biz.example"], ids["staff@biz.example"]
    u.set_role("staff@biz.example", "owner", actor="cli")             # CLI קידם — לא A
    u.set_role("staff@biz.example", "staff", actor=f"user:{oid}")     # הורדה — לא «עשייה»
    assert team_made(svc.db, oid, clock.now - timedelta(days=1)) == set()
    u.reset_credentials("staff@biz.example", PW + "y", actor=f"user:{oid}")
    assert team_made(svc.db, oid, clock.now - timedelta(days=1)) == {sid}
    # מנהל 705 (SSSSSSSS): מי שאיפס מחזיק את הפרטים — הקשר לא תלוי בחלון
    assert team_made(svc.db, oid, clock.now + timedelta(days=1)) == {sid}
