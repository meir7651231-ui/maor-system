"""מבקר סבב 457 · QQQQQQQQ ✓ (מנהל 703: מהמסך מאפסים רק עובד/ת; לא בעלים ולא מי שהיה בעלים ב-7 ימים; התנאי אטומי
ב-UPDATE) — תקיפת התיקון מהכיוון ההפוך:
RRRRRRRR — סשן גנוב של בעלים A בעסק עם בעלים שני B: מאפס **עובדת** (מותר) ⇒ מקבל סיסמה + TOTP שלה ⇒ מקדם אותה לבעלים
(`/team/{id}/role`) ⇒ נכנס בשמה ⇒ סוגר את שתי ההתראות הרגישות («פרטי הכניסה של דנה אופסו…», «תפקיד שונה…») — כי
`_self_dismiss_blocked` חוסם רק את **מי שיצר** את ההתראה. B (העד) לא רואה כלום, ול-A יש עכשיו בעלים-בובה שני.
בעלים: גבייה סוכן · `app/service.py` → `_self_dismiss_blocked`
(+ `app/users.py` → `set_role_id` / `reset_credentials_id`).
הצעה: קידום לבעלים של מי שאופס ב-N הימים האחרונים חסום (או להפך); וההתראה של A נסגרת רק בידי בעלים שלא A קידם/איפס.
בקרות: B (בעלים אמיתי) סוגר את ההתראות של A; A לא סוגר את שלו.
"""
import pytest

from tests.test_design_382_team_reset_login import PW, _login, team  # noqa: F401


def _alerts(svc):
    return svc.db.q("SELECT id FROM messages WHERE intent='settings_changed' AND needs_owner=1")


def _puppet(api, ho, ids, u, clock):
    o2 = u.create("owner2@biz.example", "שותף", PW, role="owner")
    sid = ids["staff@biz.example"]
    rs = api.post(f"/team/{sid}/reset-login", headers=ho).json()["reset"]
    promoted = api.post(f"/team/{sid}/role", headers=ho, json={"role": "owner"}).status_code
    t = _login(api, rs["totp_secret"], clock, "staff@biz.example", pw=rs["password"])
    hp = {"Authorization": "Bearer " + t.json()["token"]} if t.status_code == 200 else None
    return o2, promoted, hp


@pytest.mark.xfail(strict=True, reason="RRRRRRRR: בעלים-בובה (אופס+קודם בידי A) סוגר את ההתראות של A")
def test_puppet_owner_cannot_close_resetters_alerts(team, svc, clock):  # noqa: F811
    api, ho, hs, ids, u, stf = team
    _, promoted, hp = _puppet(api, ho, ids, u, clock)
    if promoted != 200 or hp is None:
        return   # קידום/כניסה נחסמו — גם זה תיקון
    for row in _alerts(svc):
        api.post(f"/owner/inbox/{row['id']}/done", headers=hp)
    assert len(_alerts(svc)) == 2


def test_control_resetter_cannot_close_own_alert(team, svc, clock):  # noqa: F811
    api, ho, hs, ids, u, stf = team
    u.create("owner2@biz.example", "שותף", PW, role="owner")
    api.post(f"/team/{ids['staff@biz.example']}/reset-login", headers=ho)
    (row,) = _alerts(svc)
    assert api.post(f"/owner/inbox/{row['id']}/done", headers=ho).status_code in (403, 409, 422)


def test_control_real_second_owner_closes(team, svc, clock):  # noqa: F811
    api, ho, hs, ids, u, stf = team
    o2 = u.create("owner2@biz.example", "שותף", PW, role="owner")
    api.post(f"/team/{ids['staff@biz.example']}/reset-login", headers=ho)
    h2 = {"Authorization": "Bearer " + _login(api, o2["totp_secret"], clock, "owner2@biz.example").json()["token"]}
    (row,) = _alerts(svc)
    assert api.post(f"/owner/inbox/{row['id']}/done", headers=h2).status_code == 200
