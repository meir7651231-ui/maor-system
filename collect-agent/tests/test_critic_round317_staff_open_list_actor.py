"""מבקר סבב 317 (גבי חיבורים · גבי משפט): עובד/ת במסע העסק החדש — אישור רשימת הפתוחות נרשם על שם בעל העסק.

נבדק [מאומת, REQUIRE_USER_LOGIN=1 + TOTP, עובד/ת staff]:
  ✓ «שולם» (POST /invoices/{iid}/mark-paid) ⇒ 200, ביומן `user:2 invoice_marked_paid`;
    «אשר ושלח» ⇒ 200, `user:2 approve`;
    מעבר מקור ⇒ 403 «רק בעל העסק יכול לשנות: מקור הנתונים» + `settings_sensitive_refused`.
  🟡 Y · app/main.py → open_list_confirm (POST /open-list/confirm): `svc.confirm_open_list(...)` נקרא
    **בלי actor** ⇒ ברירת המחדל "owner".
    עובדת שאישרה את רשימת הפתוחות — כולל סימון «כבר שולם» שסוגר חשבוניות ומבטל תזכורות — נרשמת ביומן
    כ-`owner open_list_confirmed`. מי סגר חוב ומי אישר לתזכר לא ניתן לשחזור (אותו פער של 291/292 במסלול אחר).
    צפוי: `request.state.actor`.
"""
from __future__ import annotations

import pytest

from tests.test_critic_round201_staff_promise_decision import _api


def _staff_confirms(svc, clock, monkeypatch):
    api, hdr, _cid = _api(svc, clock, monkeypatch)
    staff = hdr("staff")   # קוד TOTP חד-פעמי ⇒ כניסה אחת
    pend = [x["id"] for x in svc.open_list()["pending"]]
    r = api.post("/open-list/confirm", json={"still_open": pend[:1], "paid": pend[1:]}, headers=staff)
    assert r.status_code == 200, r.text
    return api, staff


def test_staff_mark_paid_attributed_control(svc, clock, monkeypatch):
    api, staff = _staff_confirms(svc, clock, monkeypatch)
    iid = svc.db.one("SELECT id FROM invoices WHERE status='open' ORDER BY id")["id"]
    assert api.post(f"/invoices/{iid}/mark-paid", headers=staff).status_code == 200
    assert svc.db.one("SELECT actor FROM audit WHERE action='invoice_marked_paid'")["actor"].startswith("user:")


@pytest.mark.xfail(strict=True, reason="סבב 317 Y: אישור רשימת הפתוחות ע״י עובדת נרשם כ-owner")
def test_staff_open_list_confirm_attributed_to_staff(svc, clock, monkeypatch):
    _staff_confirms(svc, clock, monkeypatch)
    assert svc.db.one("SELECT actor FROM audit WHERE action='open_list_confirmed'")["actor"].startswith("user:")
