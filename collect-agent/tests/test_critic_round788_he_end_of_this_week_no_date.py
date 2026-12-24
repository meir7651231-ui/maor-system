"""מבקר 788 · CCCCCCCCCCCCCCCCCCCCC 🟠: «אשלם עד סוף השבוע» ⇒ הבטחה בלי תאריך (אנגלית ⇒ 14.11).

f8e36334 (מנהל 967) הוסיף «I'll pay by the end of the week» ⇒ 14.11 ו-«…end of next week» / «בסוף השבוע הבא» ⇒ 19.11,
אבל הצירוף העברי הנפוץ ביותר — השבוע הנוכחי — נשאר בלי מועד: «אשלם עד סוף השבוע», «אשלם בסוף השבוע», «אשלם עד סוף
השבוע הזה» ⇒ PROMISE, promise_date=None ⇒ אין מועד-מעקב, הבעלים לא יודע/ת מתי לבדוק. וגם «I'll pay end of week» (בלי
the/by) ⇒ בלי תאריך. «בסופ״ש» / «I'll pay this weekend» ⇒ 14.11 (עובד).
"""
import datetime as dt

import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

# מנהל 969: «I'll pay end of week» נסגר (⇒ 14.11) ועבר לבדיקה רגילה למטה; העברית נשארת פתוחה (נעילת 712).
NO_DATE = ["אשלם עד סוף השבוע", "אשלם בסוף השבוע", "אשלם עד סוף השבוע הזה"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="CCCCCCCCCCCCCCCCCCCCC: «אשלם עד סוף השבוע» ⇒ בלי תאריך")
@pytest.mark.parametrize("text", NO_DATE)
def test_end_of_this_week_has_date(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and d.promise_date is not None, (d.intent, d.promise_date)
    assert dt.date(2026, 11, 11) <= dt.date.fromisoformat(str(d.promise_date)) <= dt.date(2026, 11, 14)


@pytest.mark.parametrize(("text", "date"), [("I'll pay by the end of the week", "2026-11-14"),
                                            ("I'll pay end of week", "2026-11-14"),
                                            ("אשלם בסוף השבוע הבא", "2026-11-19"), ("אשלם בסופ״ש", "2026-11-14")])
def test_control_week_dates(text, date):
    d = _d(text)
    assert d.intent is Intent.PROMISE and str(d.promise_date) == date
