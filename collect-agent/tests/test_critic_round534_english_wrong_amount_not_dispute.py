"""מבקר סבב 534 (🟡, גבי מנוע): «wrong amount» / «incorrect amount» / «amount is too high» לא מזוהים כמחלוקת.

[מאומת] בעברית «סכום שגוי» ו«הסכום לא נכון» ⇒ DISPUTE (הלקוח מסומן במחלוקת, התזכורות נעצרות עד שבעל העסק בודק).
באנגלית המשפט המלא מזוהה («the amount is incorrect», «That amount is wrong», «I was overcharged», «double charge»),
אבל התשובה הקצרה — בדיוק הצורה של תשובת SMS לסט האנגלי (792) — ⇒ `detect` = [UNKNOWN]:
«wrong amount», «Wrong amount!», «incorrect amount», «amount is too high».
UNKNOWN ⇒ אין `disputed` ⇒ התזכורות ממשיכות לדרוש סכום שהלקוח כתב שהוא שגוי (מחלוקת = עצירה, ברוח §30א/הגנת הצרכן
ו-153: אין בקשת כסף בלי עין אנושית על חוב שנטען שגוי). נבדק מקצה לקצה ב-SMS: «סכום שגוי» ⇒ disputed=1,
«wrong amount» ⇒ disputed=0.
מצופה: «(wrong|incorrect) amount» / «amount (is )?(too high|wrong|incorrect)» ⇒ DISPUTE, כמו העברית.
✓ נבדק בלי ממצא: «You charged me twice», «I was overcharged», «The amount is wrong», «I do not owe you anything».
ℹ️ «I can pay half now» / «I can only pay 300» ⇒ UNKNOWN — וגם בעברית («אני יכול לשלם חצי עכשיו», «רק 300») — עקבי,
  לא נרשם; «half now and half next month» ⇒ plan_request בשתי השפות.
רכיב: app/conversation.py → PATTERNS[Intent.DISPUTE] (אין צורה קצרה «wrong/incorrect amount» בלי נושא ופועל).
"""
from __future__ import annotations

import pytest

from app.conversation import Intent, detect

XF = pytest.mark.xfail(strict=True, reason="534: «wrong amount» באנגלית קצרה לא מזוהה כמחלוקת")


@pytest.mark.parametrize("text", ["סכום שגוי", "The amount is wrong", "the amount is incorrect", "I was overcharged"])
def test_control_disputes(text):
    assert Intent.DISPUTE in detect(text)


def test_control_hebrew_wrong_amount_marks_dispute(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "סכום שגוי")
    assert svc.db.one("SELECT disputed FROM customers WHERE phone='050-1234567'")["disputed"] == 1


@XF
@pytest.mark.parametrize("text", ["wrong amount", "Wrong amount!", "incorrect amount", "amount is too high"])
def test_short_wrong_amount_is_dispute(text):
    assert Intent.DISPUTE in detect(text)


@XF
def test_inbound_wrong_amount_marks_dispute(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "wrong amount")
    assert svc.db.one("SELECT disputed FROM customers WHERE phone='050-1234567'")["disputed"] == 1
