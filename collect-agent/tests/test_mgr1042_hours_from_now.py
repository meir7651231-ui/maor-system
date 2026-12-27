"""מנהל 1042 · מבקר 854 נסגר: «N שעות מהיום / מעכשיו» / «N hours from now» ⇒ היום + שעות // 24 (היה: בלי תאריך).

שומרים גם על הגבולות: עד 24 שעות ⇒ היום / מחר לפי החלוקה, סכום לצד המשך נשאר, שלילה ו«שילמתי» לא נהיים הבטחה,
ושאלה באנגלית נשארת בלי תאריך.
"""
import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize(("text", "want"), [
    ("אשלם 24 שעות מעכשיו", "2026-11-09"),
    ("אשלם 1 שעות מעכשיו", "2026-11-08"),
    ("אשלם 30 שעות מעתה", "2026-11-09"),
    ("אשלם 96 שעות מהיום", "2026-11-12"),
    ("I'll pay 30 hrs from today", "2026-11-09"),
    ("I'll pay 72 hours from now", "2026-11-11"),
    ("I will pay 5 hours from now", "2026-11-08"),
])
def test_hours_from_now_dates(text, want):
    d = _d(text)
    assert d.intent == Intent.PROMISE and str(d.promise_date) == want, (d.intent, d.promise_date)
    assert d.stop == Stop.PAUSE and not d.auto_send


def test_number_of_hours_is_not_an_amount():
    d = _d("אשלם 48 שעות מהיום")
    assert not getattr(d, "promise_amount", None)


@pytest.mark.parametrize("text", ["שילמתי 48 שעות מהיום", "אני לא אשלם 48 שעות מהיום"])
def test_not_a_promise(text):
    d = _d(text)
    assert d.intent != Intent.PROMISE and d.promise_date is None and not d.auto_send


def test_english_question_keeps_no_date():
    assert _d("I'll pay 48 hours from now?").promise_date is None
