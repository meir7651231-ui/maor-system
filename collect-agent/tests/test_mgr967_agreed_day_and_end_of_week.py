"""מנהל 967 · שארית 966 (ב) + שארית 965 (ג).

966 (ב): «הסכמנו שאשלם ב-15», «סגרנו שאני משלמת ב-15», «כמו שסיכמנו אשלם עד ה-15» ⇒ היו הבטחה **בלי מועד** — הלקוח נשאל
         «עד איזה תאריך?» על מועד שכבר נקב. עכשיו הפתיח נמחק לפני חילוץ המועד (רק כשמיד אחריו פועל תשלום בגוף ראשון).
965 (ג): «I'll pay by the end of the week», «you'll have it by the end of the week» ⇒ היו הבטחה בלי מועד. עכשיו: השבת
         הקרובה (כמו «by the weekend»); «after the end of the week» ⇒ יום ראשון (כמו «after the weekend»).
         בעברית «אשלם בסוף השבוע» נשאר בלי מועד — ננעל במכוון במנוע 712; לא שונה כאן.
היום בבדיקות: יום ראשון 8.11.2026.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize(("text", "date"), [
    ("הסכמנו שאשלם ב-15", "2026-11-15"), ("הסכמנו שאעביר ב-15", "2026-11-15"), ("הסכמנו שאשלם עד ה-15", "2026-11-15"),
    ("סיכמנו שנשלם ב-15", "2026-11-15"), ("קבענו שאשלם ב-15", "2026-11-15"), ("סגרנו שאני משלמת ב-15", "2026-11-15"),
    ("כמו שסיכמנו אשלם ב-15", "2026-11-15"), ("כמו שסיכמנו, אשלם ב-15", "2026-11-15"),
    ("כמו שאמרתי אשלם ב-15", "2026-11-15"), ("כפי שהבטחתי אעביר עד ה-20", "2026-11-20"),
])
def test_agreed_preamble_keeps_day_of_month(text, date):
    d = _d(text)
    assert d.intent is Intent.PROMISE and str(d.promise_date) == date, (d.intent, d.promise_date)


@pytest.mark.parametrize(("text", "bare"), [
    ("הסכמנו שאשלם ב-15", "אשלם ב-15"), ("סיכמנו שאשלם ביום שישי", "אשלם ביום שישי"),
    ("כמו שסיכמנו אשלם מחר", "אשלם מחר"), ("הסכמנו שאשלם ב-15 לחודש", "אשלם ב-15 לחודש"),
    ("סיכמנו שאשלם ב-3 תשלומים", "אשלם ב-3 תשלומים"), ("הסכמנו שאשלם ב-500", "אשלם ב-500"),
])
def test_agreed_preamble_reads_like_the_bare_sentence(text, bare):
    a, b = _d(text), _d(bare)
    assert (a.intent, a.promise_date) == (b.intent, b.promise_date)


@pytest.mark.parametrize("text", [
    "סיכמנו שאשלם 800", "סיכמנו שלא אשלם ב-15", "לא סיכמנו שאשלם ב-15", "סיכמנו שאשלם ב-15 רק 800",
    "סיכמנו שתשלמו ב-15", "כמו שסיכמנו שילמתי ב-15",
])
def test_dispute_unchanged_and_no_date(text):
    d = _d(text)
    assert d.intent is Intent.DISPUTE and d.promise_date is None, (d.intent, d.promise_date)


@pytest.mark.parametrize("text", [
    "I'll pay by the end of the week", "I'll pay at the end of the week", "I'll pay by end of week",
    "I'll pay end of this week", "you'll have it by the end of the week", "I'll transfer it before the end of the week",
])
def test_end_of_week_is_coming_saturday(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and str(d.promise_date) == "2026-11-14", (d.intent, d.promise_date)


@pytest.mark.parametrize(("text", "same_as"), [
    ("I'll pay by the end of the week", "I'll pay by the weekend"),
    ("I'll pay after the end of the week", "I'll pay after the weekend"),
])
def test_end_of_week_matches_weekend_wording(text, same_as):
    a, b = _d(text), _d(same_as)
    assert (a.intent, a.promise_date) == (b.intent, b.promise_date)


def test_cant_pay_until_end_of_week_reads_like_until_friday():
    # «I can't pay until friday» ⇒ הבטחה ל-13.11 (קיים מקודם); «until the end of the week» ⇒ אותה כוונה, השבת הקרובה.
    a, b = _d("I can't pay until the end of the week"), _d("I can't pay until friday")
    assert a.intent is b.intent is Intent.PROMISE and str(a.promise_date) == "2026-11-14"


@pytest.mark.parametrize(("text", "date"), [
    ("I'll pay by the end of next week", "2026-11-19"), ("אשלם בסוף השבוע הבא", "2026-11-19"),
    ("בסוף השבוע אני לא זמינה, אשלם ביום שני", "2026-11-09"),
])
def test_explicit_dates_still_win(text, date):
    assert str(_d(text).promise_date) == date


@pytest.mark.parametrize("text", [
    "שילמתי בסוף השבוע", "שילמתי בסוף השבוע שעבר", "I paid at the end of last week", "אין לי כסף עד סוף השבוע",
    "לא אשלם עד סוף השבוע", "I won't be able to pay by the end of the week", "עד סוף השבוע", "by the end of the week",
    "אל תפנו אליי עד סוף השבוע", "I'll pay by the end of the week after next", "i'll pay this week", "אשלם השבוע",
    # מנוע 712 — ננעל במכוון, לא שונה: «סוף השבוע» בעברית נשאר בלי מועד
    "אשלם בסוף השבוע", "אשלם עד סוף השבוע", "תקבלו עד סוף השבוע", "אשלם אחרי סוף השבוע",
])
def test_not_a_dated_promise(text):
    assert _d(text).promise_date is None
