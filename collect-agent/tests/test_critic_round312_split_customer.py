"""מבקר סבב 312 (גבי חיבורים · גבי משפט): אחרי מעבר API ⇒ CSV אותו אדם מתפצל לשני לקוחות — ייצוא בקשת העיון חסר.

נבדק [מאומת]:
  ✓ אימות 311 S (מנהל 495): חשבונית ירוקה ⇒ iCount — חשבוניות הספק הקודם מסומנות (adopted_from), תזכורת חוזרת לאישור
    עם `api_from_previous_source`; הלוך-חזור GI ⇒ iCount ⇒ GI: החשבוניות חוזרות להיות של GI (adopted_from מתנקה),
    האישור עובר בלי «הסכום עדיין פתוח», ונשלחת תזכורת אחת. ℹ️ על התזכורות שבתור נשארת התווית
    `api_from_previous_source` גם אחרי החזרה (סטטוס ישן). ✓ 492/493 ירוקים. 🟡 R (310) — עדיין פתוח.
  ✓ אחרי המעבר: אותו טלפון בקובץ ⇒ תזכורת **אחת** מאוחדת לשתי החשבוניות; «הסר אותי» מסיר את שתי הרשומות.
  🟡 U · app/service.py → import_csv/ingest (מפתח לקוח `phone:…` מול `cl1` של ה-API) + customer_data_export: דנה (cl1)
    עם תזכורות ותשובה («אשלם בשבוע הבא») ⇒ מעבר ל-CSV ⇒ אותה שורה בקובץ ⇒ החשבונית 1001 עוברת ללקוח **חדש**
    (`phone:972501234567`), וכל ההתכתבות נשארת אצל הישן. ייצוא «בקשת עיון» מהלקוח של החשבונית: 0 הודעות (במקום 3);
    מהלקוח הישן: 3 הודעות בלי חשבונית. בעל עסק שמשיב לבקשת עיון (סעיף 13) מוסר מידע חלקי בלי לדעת.
    צפוי: אותו אדם (אותו טלפון/לקוח מאומץ) ⇒ רשומה אחת, או ייצוא שמאחד את כל הרשומות של אותו אדם.
"""
from __future__ import annotations

import pytest


def _switched_with_history(svc):
    svc.sync()
    svc.confirm_open_list([x["id"] for x in svc.open_list()["pending"]], [])
    svc.plan()
    for x in svc.db.q("SELECT id FROM reminders"):
        svc.approve(x["id"])
    svc.dispatch()
    svc.inbound("sms", "050-1234567", "אשלם בשבוע הבא")
    before = svc.db.one("SELECT count(*) n FROM messages WHERE customer_id=1")["n"]
    svc.update_design_settings({"source": {"system": "csv"}}, "owner", True)
    svc.import_csv("מספר חשבונית,שם לקוח,טלפון,סכום,תאריך לתשלום\n1001,דנה כהן,050-1234567,1200,2026-10-01\n".encode())
    return before


def test_history_exists_before_switch_control(svc):
    assert _switched_with_history(svc) == 3


@pytest.mark.xfail(strict=True, reason="סבב 312 U: אחרי מעבר API⇒CSV ייצוא העיון של לקוח החשבונית חסר את ההתכתבות")
def test_access_export_of_invoice_customer_includes_history(svc):
    before = _switched_with_history(svc)
    cid = svc.db.one("SELECT customer_id FROM invoices WHERE number='1001'")["customer_id"]
    d = svc.customer_data_export(cid, "owner")
    assert len(d["messages"]) >= before and [i["number"] for i in d["invoices"]] == ["1001"]
