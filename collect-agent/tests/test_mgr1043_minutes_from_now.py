"""מנהל 1043 · מבקר 855: «אשלם 30 דקות מעכשיו» / «חצי שעה מעכשיו» / «30 minutes from now» ⇒ היו הבטחה בלי תאריך
(«עד מתי?» + השהיה 3 ימים). עכשיו: משך קצר מיממה + «מעכשיו / מהיום / from now» ⇒ היום. גם «בשעה הקרובה»."""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", [
    "אשלם שעה מעכשיו", "אשלם רבע שעה מעכשיו", "אשלם עשר דקות מעכשיו", "אשלם כמה דקות מעכשיו", "אשלם 45 דקות מהרגע",
    "אשלם בשעה הקרובה", "אשלם בשעתיים הקרובות",
    "I'll pay an hour from now", "I'll pay half an hour from now", "I'll pay a few minutes from now",
    "I'll pay 45 mins from now",
])
def test_short_duration_from_now_is_today(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and str(d.promise_date) == "2026-11-08", (d.intent, d.promise_date)
    assert "partial_promise" not in d.tags      # המספר הוא משך, לא סכום (1041)


def test_amount_next_to_duration_kept():
    d = _d("אשלם 500 שעה מעכשיו")
    assert str(d.promise_date) == "2026-11-08" and "partial_promise" in d.tags and "500" in d.owner_summary


@pytest.mark.parametrize("text", ["אשלם 48 שעות מהיום", "I'll pay 48 hours from now"])
def test_hours_over_a_day_unchanged(text):          # 1042
    assert str(_d(text).promise_date) == "2026-11-10"


@pytest.mark.parametrize("text,intent", [
    ("will you pay 30 minutes from now?", Intent.UNKNOWN),      # שאלה באנגלית
    ("לא אשלם 30 דקות מעכשיו", Intent.DISPUTE),
    ("שילמתי 30 דקות מעכשיו", Intent.PAID_CLAIM),
])
def test_not_a_promise(text, intent):
    d = _d(text)
    assert d.intent is intent and d.promise_date is None


def test_duration_after_event_stays_undated():      # 1041: «אחרי המשכורת» אינו מעוגן
    assert _d("אשלם 30 דקות אחרי המשכורת").promise_date is None
