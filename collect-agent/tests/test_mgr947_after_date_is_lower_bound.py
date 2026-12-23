"""מנהל 947 · שארית 946 (ב): «אחרי <מועד>» / «later than <מועד>» הוא גבול תחתון, לא מועד התשלום.

לפני: «can I pay later than the 15th?» / «I'll pay after the 15th» / «אשלם אחרי יום ראשון» ⇒ הבטחה **עד** 15.11:
«רשמנו שהתשלום צפוי עד יום ראשון 15.11», כרטיס «התחייב/ה לשלם עד 15.11», ותזכורת ב-16.11 — ההפך ממה שנכתב.
אחרי: הבטחה בלי תאריך («עד איזה תאריך בערך?»), השהיה עד יום אחרי הגבול (כשהוא 3–14 ימים קדימה), והכרטיס אומר «אחרי».
היום בהקשר הבדיקה: 8.11.2026 (ראשון).
"""
from datetime import date

import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx

F15, F13, F20 = date(2026, 11, 15), date(2026, 11, 13), date(2026, 11, 20)

AFTER = [
    ("can I pay later than the 15th?", F15), ("can I pay a bit later than the 15th?", F15),
    ("I'll pay later than the 15th", F15), ("I will pay after the 15th", F15), ("can I pay after the 15th?", F15),
    ("I can only pay after the 15th", F15), ("I can pay after the 15th", F15),
    ("I'll pay sometime after the 15th", F15),
    ("I'll pay right after the 15th", F15), ("can I pay later than friday?", F13), ("I'll pay after friday", F13),
    ("I'll pay after nov 20", F20), ("I'll pay after 20/11", F20), ("I'll pay after the 20th of november", F20),
    ("אשלם אחרי יום ראשון", F15), ("אפשר לשלם אחרי יום ראשון?", F15), ("אשלם אחרי 15.11", F15),
    ("אשלם אחרי ה-15 לחודש", F15),
]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text,floor", AFTER)
def test_after_date_is_not_recorded_as_by_date(text, floor):
    d = _d(text)
    assert d.intent is Intent.PROMISE and d.stop is Stop.PAUSE
    assert d.promise_date is None, d.promise_date
    assert "עד איזה תאריך" in (d.reply or "") and "רשמנו שהתשלום צפוי" not in (d.reply or ""), d.reply


@pytest.mark.parametrize("text,floor", AFTER)
def test_no_reminder_before_the_date_the_customer_named(text, floor):
    d = _d(text)
    assert d.pause_until == date.fromordinal(floor.toordinal() + 1), d.pause_until
    assert "promise_after_date" in d.tags


@pytest.mark.parametrize("text,floor", AFTER)
def test_owner_card_says_after_not_by(text, floor):
    s = _d(text).owner_summary
    assert "אחרי" in s and "בלי תאריך סופי" in s and "התחייב/ה לשלם עד" not in s, s


@pytest.mark.parametrize("text", ["I'll pay after tomorrow", "I'll pay later than tomorrow", "אשלם אחרי מחר"])
def test_near_floor_keeps_default_three_day_pause(text):
    """גבול קרוב מ-3 ימים ⇒ ההשהיה הרגילה (לא מקצרים אותה)."""
    d = _d(text)
    assert d.promise_date is None and d.pause_until == date(2026, 11, 11) and "עד איזה תאריך" in d.reply


@pytest.mark.parametrize("text", ["I'll pay after the 10th of january", "can I pay later than the 15th of December?"])
def test_far_floor_asks_date_without_long_pause(text):
    """גבול מעבר ל-max_defer_days ⇒ לא משהים לבד מעבר למותר; שואלים מועד."""
    d = _d(text)
    assert d.promise_date is None and d.pause_until == date(2026, 11, 11) and "עד איזה תאריך" in d.reply
    assert "אחרי" in d.owner_summary


@pytest.mark.parametrize("text,expected", [
    ("I'll pay sometime after the 15th, by the 20th", F20),
    ("I'll pay after the 15th but before the 20th", F20),
])
def test_upper_bound_after_the_phrase_is_the_promise(text, expected):
    d = _d(text)
    assert d.promise_date == expected and "promise_after_date" not in d.tags


@pytest.mark.parametrize("text,expected", [
    # שלילה = «עד» (485 / 486)
    ("I'll pay no later than the 15th", F15), ("I'll pay not later than the 15th", F15), ("אשלם לא יאוחר מה-15", F15),
    # מועד רגיל
    ("I'll pay by the 15th", F15), ("I'll pay on the 15th", F15), ("I'll pay on friday", F13),
    # היסט מעוגן (811 / 546)
    ("I'll pay a week after the 15th", date(2026, 11, 22)), ("I'll pay the day after the 15th", date(2026, 11, 16)),
    ("I'll pay the day after tomorrow", date(2026, 11, 10)),
    # שבוע / סוף שבוע — לא עוגן של יום (ללא שינוי)
    ("I'll pay after the weekend", F15), ("I'll pay after next week", date(2026, 11, 19)),
    ("can I pay later than next week?", date(2026, 11, 19)),
    # המועד נקבע לפני הביטוי (881)
    ("אשלם בשבוע הבא אחרי יום שלישי", date(2026, 11, 17)),
])
def test_unchanged_dates(text, expected):
    d = _d(text)
    assert d.intent is Intent.PROMISE and d.promise_date == expected, (d.intent, d.promise_date)
    assert "promise_after_date" not in d.tags


@pytest.mark.parametrize("text,intent", [
    ("I can't pay later than Friday", Intent.CANT_PAY),
    ("I won't pay later than friday", Intent.DISPUTE),
])
def test_negated_forms_keep_their_intent(text, intent):
    assert _d(text).intent is intent


@pytest.mark.parametrize("text", [
    "I'll pay later than planned", "I'll pay later than usual", "אשלם אחרי ה-15", "אשלם לאחר ה-15",
])
def test_no_resolvable_floor_stays_plain_dateless(text):
    """בלי עוגן שניתן לקבע (יום בחודש לבד בעברית נשאר מעורפל) ⇒ הבטחה בלי תאריך רגילה, 3 ימים."""
    d = _d(text)
    assert d.intent is Intent.PROMISE and d.promise_date is None and d.pause_until == date(2026, 11, 11)
    assert "promise_after_date" not in d.tags
