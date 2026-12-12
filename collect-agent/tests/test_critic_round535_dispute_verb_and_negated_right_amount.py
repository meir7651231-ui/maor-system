"""מבקר סבב 535 (🟡, גבי מנוע, תוקף 799): «you charged me the wrong amount» / «not the right amount» ⇒ לא מחלוקת.

[מאומת] 799 הוסיף ל-PATTERNS[Intent.DISPUTE] את «wrong/incorrect amount» הקצר ואת «amount is wrong/not right/too high».
אבל:
- הפועל לפני «the wrong amount» מוגבל ל-`you (have|got|put|sent|wrote)` ⇒ «you charged the wrong amount»,
  «You billed me the wrong amount», «you charged me the wrong amount» ⇒ UNKNOWN (בדיוק הניסוח הטבעי לחיוב שגוי);
- התבנית השנייה דורשת את המילה `amount` ⇒ «the sum is incorrect» ⇒ UNKNOWN (אף ש-«wrong sum» ו-«the total is
  incorrect» ⇒ מחלוקת);
- שלילה מקוצרת / «right amount» שלילי: «amount isn't right», «the amount isn't correct», «This is not the right amount»,
  «Not the right amount» ⇒ UNKNOWN (אף ש-«The amount is not correct» ⇒ מחלוקת).
UNKNOWN ⇒ disputed=0 ⇒ התזכורות ממשיכות לדרוש סכום שהלקוח כתב שהוא שגוי. מקצה לקצה: «You billed me the wrong amount»
⇒ disputed=0 מול «wrong amount» ⇒ disputed=1.
✓ נבדק בלי ממצא: «what amount?», «right amount?», «the amount is fine» ⇒ לא מחלוקת; «I paid the wrong amount by mistake»
⇒ טענת תשלום (טעות של הלקוח); «amount too high», «The amount is way too high» ⇒ מחלוקת.
ℹ️ «no wrong amount, I'll pay» ⇒ dispute+promise — דו-משמעי (פסיק חסר), לא נרשם.
רכיב: app/conversation.py → PATTERNS[Intent.DISPUTE] (תוספת 799, `_EN_CLAUSE_START`).
"""
from __future__ import annotations

import pytest

from app.conversation import Intent, detect


@pytest.mark.parametrize("text", ["wrong amount", "The amount is not correct", "the total is incorrect"])
def test_control_799_disputes(text):
    assert Intent.DISPUTE in detect(text)


@pytest.mark.parametrize("text", ["what amount?", "the amount is fine"])
def test_control_not_dispute(text):
    assert Intent.DISPUTE not in detect(text)


def test_control_inbound_wrong_amount_marks_dispute(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "wrong amount")
    assert svc.db.one("SELECT disputed FROM customers WHERE phone='050-1234567'")["disputed"] == 1


@pytest.mark.xfail(strict=True, reason="GGGGGGGGGGG: פועל חיוב / «not the right amount» / «sum is incorrect» ⇒ UNKNOWN")
@pytest.mark.parametrize("text", ["you charged me the wrong amount", "You billed me the wrong amount",
                                  "the sum is incorrect", "amount isn't right", "the amount isn't correct",
                                  "This is not the right amount", "Not the right amount"])
def test_charged_wrong_or_not_right_amount_is_dispute(text):
    assert Intent.DISPUTE in detect(text)


@pytest.mark.xfail(strict=True, reason="GGGGGGGGGGG: מקצה לקצה — disputed=0")
def test_inbound_billed_wrong_amount_marks_dispute(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "You billed me the wrong amount")
    assert svc.db.one("SELECT disputed FROM customers WHERE phone='050-1234567'")["disputed"] == 1
