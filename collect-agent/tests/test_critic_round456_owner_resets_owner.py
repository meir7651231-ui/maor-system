"""מבקר סבב 456 · OOOOOOOO ✓ (מנהל 701), PPPPPPPP ✓ (מנהל 702). תחום חדש — «איפוס כניסה» ממסך הצוות (1e71efbe,
`POST /team/{id}/reset-login`):
QQQQQQQQ — בעל עסק יכול לאפס את הכניסה של **בעל עסק אחר** ומקבל את הסיסמה הזמנית + סוד ה-TOTP שלו: הבעלים השני ננעל
בחוץ (הישנים מתים, הסשנים נותקו) והמאפס נכנס בשמו. ה-docstring של `reset_credentials_id` חוסם איפוס-עצמי כי «סשן גנוב של
בעלים לא מאפס בלי עד» — אבל אותו סשן גנוב מאפס את **העד** (הבעלים השני), מקבל את פרטיו, וההתראה הרגישה («רק בעלים אחר
סוגר») נשארת בידי התוקף בלבד. השתלטות מלאה על כל חשבונות הבעלים בלי ידיעת סיסמה/TOTP נוספים.
בעלים: גבייה סוכן · `app/users.py` → `reset_credentials_id` (+ `app/main.py` → `team_reset_login`).
הצעה: בעלים ⇒ בעלים חסום מהרשת (CLI/תמיכה בלבד), או לפחות אישור-מחדש (סיסמה + קוד) של המאפס.
בקרות: בעלים ⇒ עובד/ת עובד; עובד/ת ⇒ 403; איפוס-עצמי ⇒ 422.
"""
import pytest

from tests.test_design_382_team_reset_login import PW, _login, team  # noqa: F401


def _owner2(u):
    o2 = u.create("owner2@biz.example", "שותף", PW, role="owner")
    return o2, next(r["id"] for r in u.listing() if r["email"] == "owner2@biz.example")


@pytest.mark.xfail(strict=True, reason="QQQQQQQQ: בעלים מאפס בעלים אחר ומקבל את פרטי הכניסה שלו")
def test_owner_cannot_reset_other_owner(team, svc, clock):  # noqa: F811
    api, ho, hs, ids, u, stf = team
    _, oid2 = _owner2(u)
    assert api.post(f"/team/{oid2}/reset-login", headers=ho).status_code in (403, 422)


@pytest.mark.xfail(strict=True, reason="QQQQQQQQ: הבעלים השני ננעל והמאפס נכנס בשמו")
def test_other_owner_keeps_access(team, svc, clock):  # noqa: F811
    api, ho, hs, ids, u, stf = team
    o2, oid2 = _owner2(u)
    api.post(f"/team/{oid2}/reset-login", headers=ho)
    assert _login(api, o2["totp_secret"], clock, "owner2@biz.example").status_code == 200


def test_control_owner_resets_staff(team, svc, clock):  # noqa: F811
    api, ho, hs, ids, u, stf = team
    r = api.post(f"/team/{ids['staff@biz.example']}/reset-login", headers=ho)
    assert r.status_code == 200 and r.json()["reset"]["password"]


def test_control_staff_and_self(team, svc, clock):  # noqa: F811
    api, ho, hs, ids, u, stf = team
    assert api.post(f"/team/{ids['owner@biz.example']}/reset-login", headers=hs).status_code == 403
    assert api.post(f"/team/{ids['owner@biz.example']}/reset-login", headers=ho).status_code == 422
