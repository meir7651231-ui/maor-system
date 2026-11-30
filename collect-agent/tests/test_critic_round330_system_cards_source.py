"""מבקר סבב 330 (גבי חיבורים · גבי מנוע): כרטיסי מערכת לבעלים בעסק CSV עדיין אומרים «בחשבונית ירוקה».

נבדק [מאומת]:
  ✓ אימות 329 EE (מנהל 518): חלון כפילות 15 דק׳ ל-019 נכנס — אותו נוסח +5 שנ׳/+5 דק׳ ⇒ duplicate; +14 דק׳ מצטבר (19:05),
    +16 דק׳, +שעה, +יום ⇒ מעובד; «הסר» שוב אחרי שעתיים ⇒ מעובד (opt_out נשאר 1, בלי מענה כפול). ℹ️ «שילמתי» 5 פעמים
    ⇒ 5 כרטיסים. InforU = DLR בלבד (אין נכנס).
  🟡 FF · app/service.py → delivery_report (~5308), email bounce (~4688), approve no_contact (~3566): נוסח קבוע
    «כדאי לבדוק את המספר בחשבונית ירוקה» / «אחרי תיקון הכתובת בחשבונית ירוקה…» / «יש לעדכן בחשבונית ירוקה»
    — ב-messages.body
    של כרטיסי המערכת ובשגיאת האישור, שלא עוברים את מילון המקור של inbox (מנהל 490 כיסה רק owner_actions). עסק CSV רואה
    ב-/owner/inbox: «ה-SMS לא נמסר ללקוח… כדאי לבדוק את המספר בחשבונית ירוקה.» (המשך L/307 וI/305).
"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from tests.conftest import AUTH, OWNER_TOKEN
from tests.test_morning import CSV


def _csv_failed_dlr(svc):
    object.__setattr__(svc.s, "source_system", "csv")
    svc._switch_source("csv")
    svc.import_csv(CSV.encode())
    svc.confirm_open_list([x["id"] for x in svc.open_list()["pending"]], [])
    svc.plan()
    for r in svc.db.q("SELECT id FROM reminders"):
        svc.approve(r["id"], confirm_open=True)
    svc.dispatch()
    row = svc.db.one("SELECT provider, provider_id FROM messages WHERE direction='out' AND channel='sms' "
                     "AND provider_id IS NOT NULL")
    assert svc.delivery_report(row["provider"], row["provider_id"], "failed")["matched"]
    api = TestClient(create_app(svc, owner_token=OWNER_TOKEN))
    return [m.get("body") or "" for m in api.get("/owner/inbox", headers=AUTH).json()]


def test_failed_dlr_creates_owner_card_control(svc):
    assert any("לא נמסר" in b for b in _csv_failed_dlr(svc))


@pytest.mark.xfail(strict=True, reason="סבב 330 FF: כרטיס «SMS לא נמסר» בעסק CSV — «בחשבונית ירוקה»")
def test_csv_business_dlr_card_does_not_name_greeninvoice(svc):
    cards = [b for b in _csv_failed_dlr(svc) if "לא נמסר" in b]
    assert cards and not any("חשבונית ירוקה" in b for b in cards)
