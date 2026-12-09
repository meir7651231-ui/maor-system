"""מבקר סבב 458 · RRRRRRRR ✓ (מנהל 704: קידום לבעלים חסום 7 ימים אחרי איפוס; התראה נסגרת רק בידי בעלים בלתי תלוי
במחולל, בחלון OWNER_RESET_DAYS לפני ההתראה) — תקיפת התיקון בזמן:
SSSSSSSS — «הסיסמה הזמנית» של `/team/{uid}/reset-login` אינה זמנית: אין החלפה כפויה בכניסה הראשונה ואין שום מסלול
שבו העובדת מחליפה סיסמה / סוד אימות בעצמה. ⇒ מי שאיפס מחזיק את פרטי הכניסה שלה **לתמיד**. בובה רדומה: A מאפס
עובדת (יום 0), מחכה 7 ימים ⇒ מקדם אותה לבעלים (מותר), מחכה עוד 7 ימים ⇒ כל התראה רגישה חדשה של A נסגרת בידי
«הבעלים העצמאית» — A נכנס בשמה עם הסיסמה וה-TOTP מיום 0. B (העד) לא רואה את ההתראה החדשה.
בעלים: גבייה סוכן · `app/users.py` → `reset_credentials` / `login` (אין must_change / תפוגה לסוד שהונפק לאחר)
(+ `app/service.py` → `_puppet_dismiss_blocked`: חלון הקשר נמדד מהקידום, לא מהאיפוס שעוד בתוקף).
הצעה: סוד שהונפק בידי אחר = חד-פעמי — הכניסה הראשונה מחייבת החלפת סיסמה + TOTP (ועד אז אין הרשאות בעלים), או
שהקשר «A איפס את X» נשמר עד ש-X מחליף את הפרטים בעצמו.
בקרה: B (בעלים אמיתי) סוגר את ההתראה החדשה של A.
"""
from datetime import timedelta

import pytest

from app.users import OWNER_RESET_DAYS
from tests.test_design_382_team_reset_login import PW, _login, team  # noqa: F401

WAIT = timedelta(days=OWNER_RESET_DAYS, seconds=5)


def _open(svc):
    return [r["id"] for r in svc.db.q("SELECT id FROM messages WHERE intent='settings_changed' AND needs_owner=1")]


def _hdr(api, clock, email, secret, pw=PW):
    r = _login(api, secret, clock, email, pw=pw)
    assert r.status_code == 200, r.text
    return {"Authorization": "Bearer " + r.json()["token"]}


def _uid(u, email):
    return next(r["id"] for r in u.listing() if r["email"] == email)


def _dormant(api, svc, clock, ids, u):
    a = u.create("a@biz.example", "אבי", PW, role="owner")              # A — הסשן הגנוב
    o2 = u.create("owner2@biz.example", "שותף", PW, role="owner")      # B — העד
    sid = ids["staff@biz.example"]
    ha = _hdr(api, clock, "a@biz.example", a["totp_secret"])
    rs = api.post(f"/team/{sid}/reset-login", headers=ha).json()["reset"]   # יום 0: A מקבל סיסמה + TOTP
    clock.now += WAIT
    ha = _hdr(api, clock, "a@biz.example", a["totp_secret"])
    assert api.post(f"/team/{sid}/role", headers=ha, json={"role": "owner"}).status_code == 200
    clock.now += WAIT
    u.create("y@biz.example", "יעל", PW)
    ha = _hdr(api, clock, "a@biz.example", a["totp_secret"])
    assert api.post(f"/team/{_uid(u, 'y@biz.example')}/reset-login", headers=ha).status_code == 200
    mid = _open(svc)[-1]                                                  # ההתראה החדשה של A
    return o2, rs, mid


@pytest.mark.xfail(strict=True, reason="SSSSSSSS: סוד-איפוס לא פג ⇒ בובה רדומה סוגרת התראות של המאפס")
def test_dormant_puppet_cannot_close_resetters_new_alert(team, svc, clock):  # noqa: F811
    api, ho, hs, ids, u, stf = team
    _, rs, mid = _dormant(api, svc, clock, ids, u)
    t = _login(api, rs["totp_secret"], clock, "staff@biz.example", pw=rs["password"])
    if t.status_code == 200:   # הסוד מיום 0 עדיין פותח את החשבון — A נכנס בשם «הבעלים העצמאית»
        api.post(f"/owner/inbox/{mid}/done", headers={"Authorization": "Bearer " + t.json()["token"]})
    assert mid in _open(svc)


def test_control_real_owner_closes_new_alert(team, svc, clock):  # noqa: F811
    api, ho, hs, ids, u, stf = team
    o2, _, mid = _dormant(api, svc, clock, ids, u)
    h2 = _hdr(api, clock, "owner2@biz.example", o2["totp_secret"])
    assert api.post(f"/owner/inbox/{mid}/done", headers=h2).status_code == 200
    assert mid not in _open(svc)
