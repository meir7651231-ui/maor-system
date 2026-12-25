"""מנהל 995 · מבקר 813 🟠 (שארית 993): קרוב/ה חולה / במוסד + הבטחה בגוף ראשון עם מועד ⇒ ההבטחה נרשמת גם בפסיק / נקודה
(בלי «אבל») וגם למחלה שאינה קוגניטיבית (סרטן, אשפוז). היה: CANT_PAY + השהיה של 30 יום, והמועד אבד.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text,date", [
    ("my mother has dementia, I'll pay Friday", "2026-11-13"),
    ("my mother has dementia. I'll pay Friday", "2026-11-13"),
    ("my mother is in a nursing home, I'll pay Friday", "2026-11-13"),
    ("אמא שלי בבית אבות, אשלם ביום שישי", "2026-11-13"),
    ("סבתא בבית אבות, אשלם מחר", "2026-11-09"),
    ("my mother has cancer but I'll pay Friday", "2026-11-13"),
    ("my grandmother has cancer but I'll pay Friday", "2026-11-13"),
    ("my mother has cancer, I'll pay Friday", "2026-11-13"),
    ("אמא שלי חולה בסרטן אבל אשלם ביום שישי", "2026-11-13"),
    ("אמא שלי חולה בסרטן, אשלם ביום שישי", "2026-11-13"),
])
def test_kin_illness_promise_keeps_date(text, date):
    d = _d(text)
    assert d.intent is Intent.PROMISE and str(d.promise_date) == date, (d.intent, d.promise_date)
    assert "kin_illness_then_promise" in d.tags and "sensitive" not in d.tags
    assert "קרוב/ת משפחה" in d.owner_summary and "פריסה" not in (d.reply or "")
    assert text.rstrip(".")[:40] in d.owner_summary   # בעל העסק רואה את כל ההודעה, לא רק את הסיפא


# נשאר רגיש + השהיה: הנושא אינו קרוב/ה מפורש/ת, ההבטחה של צד שלישי / מסויגת / חלקית, אבל / פטירה, או יותר ממפריד אחד
@pytest.mark.parametrize("text", [
    "she has cancer but I'll pay Friday", "I have cancer but I'll pay Friday", "I have cancer, I'll pay Friday",
    "my mother has dementia, she'll pay Friday", "אמא שלי בבית אבות, היא תשלם ביום שישי",
    "my mother has dementia, I'll try to pay Friday", "my mother has dementia, I'll pay 200 Friday",
    "my mother has cancer but I'll pay half Friday", "my mother has cancer, I'll pay when I can",
    "אמא חולה בסרטן, אשלם מחר בלי נדר",
    "my mother died but I'll pay Friday", "my mother died, I'll pay Friday", "אמא שלי נפטרה, אשלם ביום שישי",
    "my mother has cancer, I'm broke, I'll pay Friday", "my mother has cancer, I'll pay Friday, promise",
    "my mother has cancer", "אמא שלי חולה בסרטן",
    # אשפוז / טיפול נמרץ / מחלה לא מפורשת של קרוב/ה — נעול ממבקר 18 (ההבטחה לא משחררת את ההשהיה)
    "אמא שלי מאושפזת. אשלם ביום ראשון", "אמא שלי בבית חולים אבל אשלם מחר",
    "my mother is in hospital but I'll pay Friday", "my dad is in the hospital; I'll pay Monday",
    "אבא שלי בטיפול נמרץ, אשלם בשבוע הבא", "my mother has cancer and is in hospital, I'll pay Friday",
    "אמא שלי בבית אבות ועכשיו מאושפזת, אשלם מחר",
])
def test_stays_sensitive_cant_pay(text):
    d = _d(text)
    assert d.intent is Intent.CANT_PAY and "sensitive" in d.tags and d.promise_date is None, (d.intent, d.tags)


@pytest.mark.parametrize("text", [
    "my mother has cancer, I won't pay Friday", "my mother has cancer but the invoice is wrong, I'll pay Friday",
])
def test_claim_or_refusal_stays_dispute(text):
    d = _d(text)
    assert d.intent is Intent.DISPUTE and d.promise_date is None, (d.intent, d.tags)


@pytest.mark.parametrize("text,date", [("I'll pay Friday", "2026-11-13"), ("אשלם ביום שישי", "2026-11-13"),
                                       ("I'm broke, I'll pay Friday", "2026-11-13")])
def test_controls_unchanged(text, date):
    d = _d(text)
    assert d.intent is Intent.PROMISE and str(d.promise_date) == date and "kin_illness_then_promise" not in d.tags


def test_generic_sick_kin_promise_recorded_815():
    # הכרעת ראש-הצוות 25.12 (מבקר 815, גבי מנוע): «חולה» כללי בלי אשפוז + הבטחה מפורשת עם מועד ⇒ נרשם מועד
    # (היה כאן ברשימת «נשאר רגיש»). אשפוז / טיפול נמרץ — נשארים ברשימה למעלה.
    d = _d("אמא שלי חולה, אשלם מחר")
    assert d.intent is Intent.PROMISE and d.promise_date is not None
