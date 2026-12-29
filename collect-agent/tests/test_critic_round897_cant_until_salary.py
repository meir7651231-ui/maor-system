"""מבקר 897 · jjjjjjjjjjjjjjjjjjjjjjjj 🟠: «לא אוכל לשלם עד שאקבל משכורת» ⇒ UNKNOWN «❓ הודעה שלא זיהיתי».

«אין לי איך לשלם עד שתיכנס המשכורת» / «אני לא יכול לשלם עכשיו» ⇒ CANT_PAY (תקין); «לא יכול לשלם עד ה-10» ⇒ PROMISE
10.11 (תקין). אבל קושי שתלוי במשכורת בניסוח «לא אוכל / אוכל רק»: «לא אוכל לשלם עד שאקבל משכורת» / «לא אוכל לשלם לפני
המשכורת» / «אוכל לשלם רק אחרי המשכורת» / «לא אוכל לשלם לפני שאקבל משכורת» ⇒ UNKNOWN — בעל העסק מקבל «לא זיהיתי»
על לקוח שמודה בחוב ומסביר מתי יוכל לשלם; אין השהיה ואין שאלה עד מתי.
בקרות: «אין לי איך לשלם עד שתיכנס המשכורת» / «אני לא יכול לשלם עכשיו» ⇒ לא UNKNOWN.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

CASES = ["לא אוכל לשלם עד שאקבל משכורת", "לא אוכל לשלם לפני המשכורת", "אוכל לשלם רק אחרי המשכורת",
         "לא אוכל לשלם לפני שאקבל משכורת"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="jjjjjjjjjjjjjjjjjjjjjjjj: «לא אוכל לשלם עד שאקבל משכורת» ⇒ UNKNOWN")
@pytest.mark.parametrize("text", CASES)
def test_cant_until_salary(text):
    d = _d(text)
    assert d.intent != Intent.UNKNOWN, (d.intent, d.tags)


@pytest.mark.parametrize("text", ["אין לי איך לשלם עד שתיכנס המשכורת", "אני לא יכול לשלם עכשיו"])
def test_control(text):
    assert _d(text).intent != Intent.UNKNOWN
