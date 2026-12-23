"""מנהל 949 · מבקר 770 (KKKKKKKKKKKKKKKKKKKK 🟠): מילת דחיפות צמודה לביטוי זמן מאוחר אינה «היום».

הבאג: «אשלם מיד אחרי שבת» / «מיד ביום שלישי» / «מיד כשאקבל משכורת» / «I'll pay immediately after Shabbat» ⇒
promise_date=היום (8.11): ההשהיה נגמרה מחר, לבעלים «התחייב/ה לשלם עד 8.11», והלקוח/ה קיבל/ה תזכורת «ציינת… עד 8.11»
לפני המועד שנקב/ה. הכלל: «מיד / מייד / תיכף / immediately / right away» **צמוד** לביטוי זמן מאוחר ⇒ ההודעה נקראת
בדיוק כמו בלי המילה. «אשלם מיד» לבד, עם אמצעי תשלום או עם «בערב» ⇒ היום, כמו קודם.
"""
import datetime

import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

TODAY = datetime.date(2026, 11, 8)   # יום ראשון

# (עם מילת הדחיפות, אותו משפט בלי המילה) — חייבים לתת אותה הכרעה
PAIRS = [
    ("אשלם מיד אחרי שבת", "אשלם אחרי שבת"),
    ("אשלם מיד אחרי השבת", "אשלם אחרי השבת"),
    ("אשלם תיכף אחרי שבת", "אשלם אחרי שבת"),
    ("אשלם מייד אחרי שבת", "אשלם אחרי שבת"),
    ("אשלם מיד במוצאי שבת", "אשלם במוצאי שבת"),
    ("אשלם מיד אחרי יום שלישי", "אשלם אחרי יום שלישי"),
    ("אשלם מיד רק אחרי יום שלישי", "אשלם רק אחרי יום שלישי"),
    ("אשלם מיד אחרי שישי", "אשלם אחרי שישי"),
    ("אשלם מיד אחרי החג", "אשלם אחרי החג"),
    ("אשלם מיד אחרי 15.11", "אשלם אחרי 15.11"),
    ("אשלם מיד ביום שלישי", "אשלם ביום שלישי"),
    ("אשלם מיד ב-15.11", "אשלם ב-15.11"),
    ("אשלם מיד בשבוע הבא", "אשלם בשבוע הבא"),
    ("אשלם מיד כשאקבל משכורת", "אשלם כשאקבל משכורת"),
    ("אני משלמת מיד אחרי שבת", "אני משלמת אחרי שבת"),
    ("I'll pay immediately after Shabbat", "I'll pay after Shabbat"),
    ("I'll pay right away after friday", "I'll pay after friday"),
    ("I'll pay immediately on friday", "I'll pay on friday"),
    ("I'll pay immediately when I get paid", "I'll pay when I get paid"),
]

EXPECTED = {
    "אשלם מיד אחרי שבת": datetime.date(2026, 11, 15),
    "אשלם תיכף אחרי שבת": datetime.date(2026, 11, 15),
    "אשלם מיד במוצאי שבת": datetime.date(2026, 11, 14),
    "אשלם מיד ביום שלישי": datetime.date(2026, 11, 10),
    "אשלם מיד ב-15.11": datetime.date(2026, 11, 15),
    "אשלם מיד בשבוע הבא": datetime.date(2026, 11, 19),
    "אשלם מיד אחרי החג": None,
    "אשלם מיד כשאקבל משכורת": None,
    "אשלם מיד אחרי 15.11": None,
    "I'll pay immediately after Shabbat": datetime.date(2026, 11, 15),
    "I'll pay immediately on friday": datetime.date(2026, 11, 13),
    "I'll pay immediately when I get paid": None,
}

STILL_TODAY = ["אשלם מיד", "אשלם מיד, תודה", "אשלם מיד בביט", "אשלם מיד בכרטיס", "אשלם מיד בערב", "אשלם תיכף",
               "אני משלמת מיד", "I'll pay immediately", "I'll pay right away", "I'll pay right now"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _core(d, text):
    """ההכרעה בלי הציטוט של ההודעה עצמה."""
    return (d.intent, d.promise_date, d.escalate, d.owner_summary.replace(text, "…"))


@pytest.mark.parametrize("with_word,without", PAIRS)
def test_same_decision_as_without_the_word(with_word, without):
    a, b = _d(with_word), _d(without)
    assert a.intent is Intent.PROMISE
    assert a.promise_date != TODAY, a.owner_summary
    assert _core(a, with_word) == _core(b, without)


@pytest.mark.parametrize("text,expected", sorted(EXPECTED.items()))
def test_expected_dates(text, expected):
    assert _d(text).promise_date == expected


def test_after_weekday_keeps_lower_bound_card():
    d = _d("אשלם מיד אחרי 15.11")
    assert d.promise_date is None
    assert "אחרי יום ראשון 15.11" in d.owner_summary


@pytest.mark.parametrize("text", STILL_TODAY)
def test_bare_immediacy_still_today(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE
    assert d.promise_date == TODAY


def test_immediacy_before_tomorrow_unchanged():
    assert _d("אשלם מיד מחר").promise_date == datetime.date(2026, 11, 9)
