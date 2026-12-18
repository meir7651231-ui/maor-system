"""מנהל 887 (מבקר 668 MMMMMMMMMMMMMMMM 🟠, שארית 885): יום בשבוע אחרי אמירה על מתי אין / יהיה כסף.
היום ראשון 8.11.2026. «השבוע אין לי כסף, אשלם ביום שלישי» נרשם ל-10.11 — השבוע שהלקוח אמר שאין בו כסף, והתזכורת
הבאה יוצאת לפני שיש לו ממה לשלם. עכשיו: «השבוע אין כסף» ⇒ היום הזה בשבוע הבא; «בחודש הבא יהיה כסף» ⇒ המופע הראשון
של היום בחודש הבא (1.12), שמעבר ל-max_defer_days ⇒ מתקבל עד התקרה + המועד המבוקש לבעל העסק (הכרעה q21-19).
הבקרות נועלות את מה שבמכוון לא השתנה: מועד מפורש, שלילה, חלופה, «אבל אנסה», ו-881 / 883 / 885.
"""
from datetime import date

import pytest

from app.conversation import _shift_to_money_window_887, extract_date, normalize, respond
from evals.harness import build_ctx

TODAY = date(2026, 11, 8)


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text,expected", [
    ("השבוע אין לי כסף, אשלם ביום שלישי", date(2026, 11, 17)),
    ("השבוע אין לנו כסף, נשלם ביום חמישי", date(2026, 11, 19)),
    ("השבוע אני בלי כסף, ביום רביעי אשלם", date(2026, 11, 18)),
    ("השבוע אנחנו בלי כסף, נשלם ביום חמישי", date(2026, 11, 19)),
    ("no money this week, I'll pay tuesday", date(2026, 11, 17)),
    ("no cash this week, I'll pay on thursday", date(2026, 11, 19)),
])
def test_no_money_this_week_moves_weekday_to_next_week(text, expected):
    d = _d(text)
    assert d.intent.value == "promise"
    assert d.promise_date == expected


@pytest.mark.parametrize("text", [
    "בחודש הבא יהיה לי כסף, אשלם ביום שלישי",
    "רק בחודש הבא יהיה לי כסף, אשלם ביום ראשון",
    "יהיה לי כסף רק בחודש הבא, אשלם ביום חמישי",
    "I'll have money next month, I'll pay on tuesday",
    "next month I'll have money, I'll pay on tuesday",
])
def test_money_next_month_weekday_is_not_this_week(text):
    """1.12 ומעלה — מעבר ל-max_defer_days ⇒ נרשם עד התקרה (22.11), לא ליום של השבוע."""
    d = _d(text)
    assert d.intent.value == "promise"
    assert d.promise_date == date(2026, 11, 22)


@pytest.mark.parametrize("text,expected", [
    ("בחודש הבא יהיה לי כספ, אשלמ ביומ שלישי", date(2026, 12, 1)),
    ("בחודש הבא יהיה לי כספ, אשלמ ביומ ראשונ", date(2026, 12, 6)),
    ("i'll have money next month, i'll pay on tuesday", date(2026, 12, 1)),
    ("next month i'll have the money, i'll pay on friday", date(2026, 12, 4)),
])
def test_extract_date_first_weekday_of_next_month(text, expected):
    assert extract_date(text, TODAY) == (expected, False)


def test_next_month_rolls_over_december():
    assert extract_date("בחודש הבא יהיה לי כספ, אשלמ ביומ שלישי", date(2026, 12, 20)) == (date(2027, 1, 5), False)


@pytest.mark.parametrize("today,nearest,expected", [
    (date(2026, 11, 8), date(2026, 11, 10), date(2026, 11, 17)),    # ראשון
    (date(2026, 11, 9), date(2026, 11, 10), date(2026, 11, 17)),    # שני: שלישי מחר ⇒ נדחה לשבוע הבא
    (date(2026, 11, 12), date(2026, 11, 17), date(2026, 11, 17)),   # חמישי: שלישי הקרוב כבר בשבוע הבא ⇒ ללא שינוי
    (date(2026, 11, 14), date(2026, 11, 17), date(2026, 11, 17)),   # שבת: השבוע הבא מתחיל מחר
])
def test_week_shift_by_day_of_week(today, nearest, expected):
    text = normalize("השבוע אין לי כסף, אשלם ביום שלישי")
    assert _shift_to_money_window_887(text, today, nearest) == expected


@pytest.mark.parametrize("text,expected", [
    ("אשלם ביום שלישי", date(2026, 11, 10)),
    ("השבוע, ביום שלישי, אשלם", date(2026, 11, 10)),
    ("השבוע אין לי זמן, אשלם ביום שלישי", date(2026, 11, 10)),
    ("השבוע אין לי כסף, אשלם מחר", date(2026, 11, 9)),
    ("השבוע אין לי כסף, אשלם ב-20.11", date(2026, 11, 20)),
    ("השבוע אין לי כסף, אשלם ביום שלישי ה-17", date(2026, 11, 17)),
    ("השבוע אין לי כסף, אשלם בשבוע הבא", date(2026, 11, 15)),
    ("השבוע אין לי כסף, אשלם השבוע ביום שלישי", date(2026, 11, 10)),
    ("השבוע אין לי כסף, אבל אנסה לשלם ביום שלישי", date(2026, 11, 10)),
    ("השבוע אין לי כסף, אשלם ביום שלישי או רביעי", date(2026, 11, 10)),
    ("no money this week but I'll pay tuesday anyway", date(2026, 11, 10)),
    ("גם בחודש הבא לא יהיה לי כסף, אשלם ביום שלישי", date(2026, 11, 10)),
    ("גם בשבוע הבא לא יהיה לי כסף, אשלם ביום שלישי", date(2026, 11, 10)),
    ("בשבוע הבא יהיה לי כסף, אשלם ביום שלישי", date(2026, 11, 17)),          # 885
    ("next week I'll have money, I'll pay tuesday", date(2026, 11, 17)),      # 885
    ("בחודש הבא אשלם", date(2026, 11, 22)),
])
def test_controls_unchanged(text, expected):
    assert _d(text).promise_date == expected


@pytest.mark.parametrize("text,intent", [
    ("השבוע אין לי כסף", "cant_pay"),
    ("אין לי כסף עד החודש הבא, אשלם ביום שלישי", "cant_pay"),
    ("אין לי כסף השבוע, אשלם ביום שלישי", "cant_pay"),
])
def test_controls_intent_unchanged(text, intent):
    d = _d(text)
    assert d.intent.value == intent
    assert d.promise_date is None


def test_ambiguous_next_weekday_still_asks():
    d = _d("בחודש הבא יהיה לי כסף, אשלם ביום שלישי הבא")
    assert d.promise_date is None


@pytest.mark.parametrize("text,d", [
    ("השבוע אין לי כסף, אשלם ביום שלישי", date(2026, 11, 20)),            # מועד שאינו «שלישי הקרוב» ⇒ לא נוגעים
    ("השבוע אין לי כסף, אשלם ביום שלישי או ביום רביעי", date(2026, 11, 10)),
    ("אשלם ביום שלישי", date(2026, 11, 10)),
    ("השבוע אין לי כסף, אשלם ביום שלישי הקרוב", date(2026, 11, 10)),
    ("no money this week, i'll pay this tuesday", date(2026, 11, 10)),
])
def test_shift_helper_leaves_date(text, d):
    assert _shift_to_money_window_887(text, TODAY, d) == d


def test_end_to_end_week(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "השבוע אין לי כסף, אשלם ביום שלישי")
    body = svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]
    assert "17.11" in body and "10.11" not in body


def test_end_to_end_month(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "בחודש הבא יהיה לי כסף, אשלם ביום שלישי")
    assert "10.11" not in svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]
