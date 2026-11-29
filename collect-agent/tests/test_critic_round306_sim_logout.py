"""מבקר סבב 306 (גבייה עיצוב · גבי חיבורים): «סימולציה: לקוח עונה» מנתקת בעלת עסק מחוברת.

נבדק [מאומת, דפדפן /app/ 390px, REQUIRE_USER_LOGIN=1, עסק CSV חדש]:
  ✓ אימות 305 (מנהל 488): I — «מיובא מקובץ CSV — מתעדכן כשמעלים קובץ חדש» (לא «חשבונית ירוקה»); J — אחרי אישור
    רשימת הפתוחות «יש לך 2 תזכורות מוכנות לאישור» + «תצוגה ואישור» ×2 (לא «הכול מטופל»).
  🟠 K · web/src/pages/Dashboard.tsx → ReplySim (מוצג בכל `live`, לא רק בדמו) + app/main.py → POST /inbound
    (`owner_or_signed`: טוקן משותף או חתימת webhook בלבד — לא סשן משתמש). בעלת עסק שנכנסה עם סיסמה+TOTP לוחצת
    «שילמתי כבר» ⇒ «שלח תשובה (סימולציה)» ⇒ 401 ⇒ ה-SPA מפרש כסשן שפג ⇒ מסך כניסה «⏱ תוקף הכניסה פג. היכנסו שוב»
    — באמצע העבודה, בלי שום קשר לתוקף. ובבטא אמיתית הכרטיס מציע «סימולציה» עם רשימת הלקוחות האמיתיים.
    docs/screens/critic-306-sim-logs-out-390.png. צפוי: הכרטיס רק בהדגמה; ו-/inbound לסשן משתמש ⇒ 403 מוסבר (לא 401).
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

from tests.test_critic_round201_staff_promise_decision import _api

DASH = Path(__file__).resolve().parents[1] / "web" / "src" / "pages" / "Dashboard.tsx"


def test_owner_session_dashboard_works_control(svc, clock, monkeypatch):
    api, hdr, _cid = _api(svc, clock, monkeypatch)
    assert api.get("/dashboard", headers=hdr("owner")).status_code == 200


@pytest.mark.xfail(strict=True, reason="סבב 306 K: POST /inbound בסשן משתמש ⇒ 401 ⇒ ה-SPA מנתק «תוקף הכניסה פג»")
def test_inbound_with_user_session_is_not_401(svc, clock, monkeypatch):
    api, hdr, _cid = _api(svc, clock, monkeypatch)
    r = api.post("/inbound", json={"channel": "sms", "sender": "050-1234567", "text": "שילמתי כבר"},
                 headers=hdr("owner"))
    assert r.status_code != 401


@pytest.mark.xfail(strict=True, reason="סבב 306 K: כרטיס הסימולציה מוצג בכל חיבור חי, לא רק בהדגמה")
def test_reply_sim_only_in_demo():
    src = DASH.read_text(encoding="utf-8")
    m = re.search(r"[^\n]{0,160}<ReplySim\s*/>", src)
    assert m and re.search(r"demo", m.group(0), re.I)
