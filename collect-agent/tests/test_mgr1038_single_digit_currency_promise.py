"""מנהל 1038 · מבקר 850 (NNNNNNNNNNNNNNNNNNNNNNN): הבטחה בסכום חד-ספרתי עם מטבע מפורש ⇒ partial_promise.

הבאג: «אשלם 8 ש"ח מחר» / «אשלם 9 ₪ מחר» / «I'll pay 8 shekels tomorrow» ⇒ PROMISE בלי partial — בעל העסק קרא
«התחייב/ה לשלם עד 9.11» כאילו כל 1,200 ₪, והתזכורות הושהו על 8 ₪. 760 / 1011 דרשו שתי ספרות.
התיקון (`_PROMISED_AMT_1038_RX`): ספרה אחת 1–9 צמודה לפועל ההבטחה + מטבע מפורש חובה. בלי מטבע — לא נוגעים.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text,agorot", [
    ('אשלם 8 ש"ח מחר', 800),
    ("אשלם 8 שקל מחר", 800),
    ("אשלם 9 ₪ מחר", 900),
    ("אשלם 1 ₪ מחר", 100),
    ("אשלם לך מחר 5 שקלים", 500),
    ("אשלם רק 5 ₪ היום", 500),
    ("אעביר 7 שקלים מחר", 700),
    ("אשלם 8 שקל ביום שישי", 800),
    ("I'll pay 8 shekels tomorrow", 800),
    ("I can pay just 5 nis tomorrow", 500),
])
def test_single_digit_with_currency_is_partial(text, agorot):
    d = _d(text)
    assert d.intent is Intent.PROMISE and "partial_promise" in d.tags, (d.intent, d.tags)
    assert d.promised_agorot == agorot
    assert "היתרה" in d.owner_summary and "נשארת פתוחה" in d.owner_summary


@pytest.mark.parametrize("text", [
    "אשלם 8 מחר",            # בלי מטבע — אולי שעה / יום; לא נוגעים
    "אשלם 5 מחר",
    "אשלם ב-8 בערב",         # שעה (1037)
    "אשלם 8 שקל בחודש",      # פריסה חודשית, לא סכום חד-פעמי
    "אשלם 8 שקלים כל חודש",
    "I'll pay 5 nis a month",
    "אשלם ב-8 שקל",          # לא צמוד לפועל
    "אשלם 8.5 שקל מחר",      # עשרוני — לא ספרה בודדת (שארית)
])
def test_no_single_digit_amount(text):
    d = _d(text)
    assert d.promised_agorot is None and "partial_promise" not in d.tags, (d.intent, d.tags)


def test_foreign_currency_single_digit_stays_flagged_not_partial():
    d = _d("אשלם 8 דולר מחר")
    assert "promise_foreign_currency" in d.tags and "partial_promise" not in d.tags
    assert d.promised_agorot is None


def test_percent_single_digit_unchanged():
    d = _d("אשלם 8% מחר")
    assert d.promised_agorot == 9600


def test_refusal_and_past_not_promise():
    assert _d("לא אשלם 8 שקל").intent is not Intent.PROMISE
    assert _d('שילמתי 8 ש"ח').intent is Intent.PAID_CLAIM


def test_two_single_digit_parts():
    d = _d("אשלם 5 שקל היום ו-5 שקל מחר")
    assert d.promised_agorot == 500 and "second_partial_promised" in d.tags


def test_two_digit_controls_unchanged():
    assert _d("אשלם 10 מחר").promised_agorot == 1000
    assert _d("אשלם 300 מחר").promised_agorot == 30000
