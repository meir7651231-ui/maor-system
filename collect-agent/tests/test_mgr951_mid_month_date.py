"""מנהל 951 · מבקר 772 (MMMMMMMMMMMMMMMMMMMM 🟡): אמצע החודש הנוכחי = ה-15, לא «בלי תאריך».

היום ראשון 8.11. לפני: «אשלם באמצע החודש» / «I'll pay mid-month» / «I'll pay in the middle of the month» ⇒
promise_date=None + «עד איזה תאריך?», בעוד «בסוף החודש» ו«באמצע דצמבר» כבר מתוארכים. אחרי: ה-15 בחודש הנוכחי,
כל עוד הוא היום או בעתיד. אחרי ה-15 לא ברור אם הכוונה לחודש הבא ⇒ נשאר מעורפל (שואלים), במכוון.
"""
from datetime import date

import pytest

from app.conversation import Intent, extract_date, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


MID = ["אשלם באמצע החודש", "אשלם עד אמצע החודש", "אשלם לקראת אמצע החודש", "אעביר באמצע החודש הזה",
       "I'll pay mid-month", "I'll pay mid month", "I'll pay midmonth", "I'll pay by mid-month",
       "I'll pay in the middle of the month", "I'll pay in the middle of this month"]
# מה שבמכוון לא השתנה: (משפט, כוונה, מועד)
UNCHANGED = [
    ("אשלם באמצע השבוע", Intent.PROMISE, None),
    ("אשלם באמצע החודש שעבר", Intent.PROMISE, None),
    ("לא אשלם באמצע החודש", Intent.DISPUTE, None),
    ("שילמתי באמצע החודש", Intent.PAID_CLAIM, None),
    ("I paid mid-month", Intent.PAID_CLAIM, None),
    ("אשלם בסוף החודש", Intent.PROMISE, date(2026, 11, 22)),      # תקרת 14 יום — כמו קודם
    ("אשלם באמצע החודש הבא", Intent.PROMISE, date(2026, 11, 22)),
    ("I'll pay mid next month", Intent.PROMISE, date(2026, 11, 22)),
]


@pytest.mark.parametrize("text", MID)
def test_mid_month_is_the_15th(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and d.promise_date == date(2026, 11, 15), (d.intent, d.promise_date)


@pytest.mark.parametrize("text,intent,when", UNCHANGED)
def test_unchanged(text, intent, when):
    d = _d(text)
    assert (d.intent, d.promise_date) == (intent, when)


@pytest.mark.parametrize("text", ["אשלם באמצע החודש", "i'll pay mid-month", "i'll pay in the middle of the month"])
@pytest.mark.parametrize("today,expected", [
    (date(2026, 11, 1), (date(2026, 11, 15), False)),
    (date(2026, 11, 15), (date(2026, 11, 15), False)),   # ה-15 עצמו ⇒ היום
    (date(2026, 11, 16), (None, True)),                  # ה-15 עבר ⇒ מעורפל, לא ניחוש של החודש הבא
    (date(2026, 12, 31), (None, True)),
])
def test_boundary_by_today(text, today, expected):
    assert extract_date(text, today) == expected
