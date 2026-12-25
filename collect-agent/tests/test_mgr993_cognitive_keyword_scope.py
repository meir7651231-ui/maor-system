"""מנהל 993 · מבקר 811 🟠 (רגרסיה מ-991): מילת המפתח דמנציה / אלצהיימר / בית אבות לא נספרת בשלילה, אצל חיית מחמד
או בהקשר זר; וקרוב/ה עם ירידה קוגניטיבית + «אבל» + הבטחה עם מועד ⇒ ההבטחה נרשמת (היה: CANT_PAY + השהיה של 30 יום).
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", [
    "she doesn't have dementia, she just forgot", "she doesn’t have Alzheimer's", "she does not have dementia",
    "she has no dementia", "היא לא בבית אבות, היא בחופש", "היא כבר לא בבית אבות",
    "my dog has Alzheimer's", "my cat has dementia",
    "I donate to the Alzheimer's foundation every month", "I'm a nurse at a dementia ward",
    "I have dementia insurance", "dementia runs in my family", "I work with dementia patients",
])
def test_negated_or_unrelated_not_sensitive(text):
    d = _d(text)
    assert "sensitive" not in d.tags and d.intent is not Intent.CANT_PAY, (d.intent, d.tags)


# 991 נשאר: פגיעות אמיתית ⇒ רגיש + השהיה
@pytest.mark.parametrize("text", [
    "she has dementia", "she has Alzheimer's", "She has Alzheimers", "my mom has dementia", "he is senile",
    "she has early-onset dementia", "he is in a nursing home", "היא בבית אבות", "אמא לא בבית, היא בבית אבות",
    "not sure, she has dementia", "my grandmother has dementia", "she has cancer",
])
def test_real_vulnerability_still_sensitive(text):
    d = _d(text)
    assert d.intent is Intent.CANT_PAY and "sensitive" in d.tags, (d.intent, d.tags)


@pytest.mark.parametrize("text,date", [
    ("my grandmother has dementia but I'll pay Friday", "2026-11-13"),
    ("my mom is in a nursing home, but I'll pay tomorrow", "2026-11-09"),
    ("סבתא שלי בבית אבות אבל אשלם מחר", "2026-11-09"),
])
def test_kin_cognitive_then_promise_keeps_date(text, date):
    d = _d(text)
    assert d.intent is Intent.PROMISE and str(d.promise_date) == date, (d.intent, d.promise_date)
    assert "kin_illness_then_promise" in d.tags and "sensitive" not in d.tags
    assert "קרוב/ת משפחה" in d.owner_summary and "פריסה" not in d.reply


# נשאר רגיש (הרגיש גובר): הנושא אינו קרוב/ה מפורש/ת, או שההבטחה מסויגת / חלקית / שאלה
@pytest.mark.parametrize("text", [
    "she has dementia but I'll pay Friday", "I have dementia but I'll pay Friday",
    "my grandmother has dementia but I'll try to pay Friday", "my grandmother has dementia but I'll pay 200 on Friday",
    "my grandmother has dementia but will you wait until Friday?",   # סרטן + «אבל» עבר ל-PROMISE במנהל 995 (מבקר 813)
])
def test_stays_sensitive_cant_pay(text):
    d = _d(text)
    assert d.intent is Intent.CANT_PAY and "sensitive" in d.tags and d.promise_date is None, (d.intent, d.tags)
