"""מנהל 665 · מבקר 430 PPPPPPP 🟡 [מנוע] — זיהוי-יתר של מחלוקת.

הבאג: התבנית של NNNNNNN («לא חייבת אותה») תפסה גם «אני לא חייבת אותה **עכשיו/עדיין/היום**» (עיתוי — לא מחלוקת),
והתבנית «1003 לא נכונה» (מספר מסמך) תפסה גם «הקוד 123456 לא נכון» (קוד אימות). התוצאה: disputed=1, הגבייה נעצרת,
וב«…, אשלם בסוף החודש» ההבטחה לא נרשמה כהבטחה. התיקון: אחרי הכינוי — לא תואר-זמן; לפני המספר — לא «קוד/אימות/סיסמה».
"""
from __future__ import annotations

import pytest

from app.conversation import detect


def _intents(t):
    return [i.value for i in detect(t)]


@pytest.mark.parametrize("text", [
    "אני לא חייבת אותה עכשיו, אשלם בסוף החודש",
    "אני לא חייבת אותה עדיין, המועד עוד לא הגיע",
    "אני לא חייב אותו היום",
    "אני לא חייבת אותה כרגע",
    "אני לא חייבת אותה עד סוף החודש",
    "הקוד 123456 לא נכון, שלחו שוב קישור",
    "קוד אימות 4821 לא נכון",
])
def test_timing_or_code_not_dispute(text):
    assert "dispute" not in _intents(text)


@pytest.mark.parametrize("text", [
    "אני לא חייבת אותה",
    "אני לא חייבת אותה בכלל",
    "אני לא חייבת אותה עד שתתקנו את המזגן",
    "1003 לא נכונה",
    "חשבונית 1003 לא נכונה",
])
def test_real_dispute_kept(text):
    assert "dispute" in _intents(text)


def test_timing_with_promise_is_promise():
    assert "promise" in _intents("אני לא חייבת אותה עכשיו, אשלם בסוף החודש")
