"""מבקר סבב 305 (גבייה עיצוב · גבי מנוע): עסק חדש לגמרי מקצה לקצה בדפדפן (390px).

המסע [מאומת, /app/ 390px, REQUIRE_USER_LOGIN=1, עסק CSV ריק]: אורביט ⇒ /connect/orbit#h=… ⇒ «הארגון זוהה»
(מייל ממולא) ⇒ סיסמה+TOTP ⇒ דשבורד ריק ⇒ הגדרות ⇒ ייבוא CSV ⇒ רשימת הפתוחות ⇒ «הכול עדיין פתוח» ⇒ אישור.
  ✓ דף החיבור: הארגון והמייל ממולאים, «אין לך עדיין משתמש? בעל/ת העסק מוסיף/ה אותך»; טוקן עם TTL מעל 300 ⇒
    «הקישור אינו תקף» (נכון). ✓ דשבורד ריק: «עוד לא הועלה קובץ CSV» + «ייבוא קובץ ←». ✓ קובץ עם טלפון אמיתי בבטא ⇒
    «הייבוא נחסם… לא יובאה אף שורה» (גלוי, role=alert). ✓ קובץ דמו ⇒ «✓ יובאו 2 חשבוניות» ⇒ רשימת הפתוחות בדשבורד.
    0 שגיאות JS (מלבד ה-403 הצפוי של הקובץ החסום).
  🟡 I · web/src/pages/Invoices.tsx (שורה 62): «מסונכרן מחשבונית ירוקה (sandbox מדומה)» קבוע — עסק CSV (וגם iCount/
    רווחית/EZcount) רואה «מסונכרן מחשבונית ירוקה» מעל שורות שמסומנות «CSV».
    docs/screens/critic-305-csv-says-greeninvoice-390.png
  🟡 J · app/service.py → confirm_open_list / web/src/pages/Dashboard.tsx: אחרי אישור רשימת הפתוחות לא נבנית אף תזכורת
    (plan() רץ רק ב-cron של הבוקר; ב-SPA אין פעולה שמכינה). בעלת העסק החדשה רואה «יש לך 0 תזכורות מוכנות לאישור» ו
    «אין מה לאשר — הכול מטופל ✨» כשמולה «באיחור 2,050 ₪» — בלי מילה על כך שהתזכורות יוכנו רק מחר בבוקר.
    docs/screens/critic-305-new-biz-all-handled-390.png. צפוי: אישור ⇒ תזכורות (לאישור) לחשבוניות שאושרו עכשיו,
    או לפחות הסבר מתי הן יוכנו במקום «הכול מטופל».
"""
from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from tests.conftest import AUTH, OWNER_TOKEN

WEB = Path(__file__).resolve().parents[1] / "web" / "src" / "pages"


def _confirmed(svc):
    svc.sync()
    api = TestClient(create_app(svc, owner_token=OWNER_TOKEN))
    pend = [x["id"] for x in svc.open_list()["pending"]]
    assert pend
    r = api.post("/open-list/confirm", json={"still_open": pend, "paid": []}, headers=AUTH)
    assert r.status_code == 200, r.text
    return api


def test_plan_after_confirm_builds_reminders_control(svc):
    _confirmed(svc)
    assert svc.plan()


@pytest.mark.xfail(strict=True, reason="סבב 305 J: אחרי אישור רשימת הפתוחות אין תזכורת עד ה-cron — «הכול מטופל»")
def test_confirm_open_list_leaves_something_to_approve(svc):
    api = _confirmed(svc)
    rows = api.get("/reminders?status=pending_approval&view=summary", headers=AUTH).json()
    assert rows


@pytest.mark.xfail(strict=True, reason="סבב 305 I: «מסונכרן מחשבונית ירוקה» קבוע גם בעסק CSV")
def test_invoices_source_label_not_hardcoded():
    src = (WEB / "Invoices.tsx").read_text(encoding="utf-8")
    assert "'מסונכרן מחשבונית ירוקה (sandbox מדומה)'" not in src
