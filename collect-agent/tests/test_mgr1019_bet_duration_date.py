"""מנהל 1019 · מבקר 833 (WWWWWWWWWWWWWWWWWWWWWW): «ב-» + משך צמוד לפועל תשלום עתידי = «תוך» המשך.

היה: «אשלם בשלושה ימים» ⇒ PROMISE בלי תאריך (שאלת «עד מתי» + 3 ימים). עכשיו כמו «אשלם תוך שלושה ימים». (היום 8.11.2026.)
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize(("text", "want"), [
    ("אשלם בשלושה ימים", "2026-11-11"), ("אשלם ב-3 ימים", "2026-11-11"), ("אשלם ב 3 ימים", "2026-11-11"),
    ("אשלם ביומיים", "2026-11-10"), ("אשלם בחמישה ימים", "2026-11-13"), ("אשלם בשבוע", "2026-11-15"),
    ("אשלם בשבועיים", "2026-11-22"), ("אשלם את הכל בשבועיים", "2026-11-22"),
    ("נעביר את החוב ב-10 ימים", "2026-11-18"), ("אעביר ביומיים", "2026-11-10"),
])
def test_bet_duration_is_within(text, want):
    d = _d(text)
    assert d.intent == Intent.PROMISE
    assert str(d.promise_date) == want


@pytest.mark.parametrize("text", [
    "אשלם בשבוע הקרוב", "אשלם בשבוע שעבר", "אשלם בשבועיים הקרובים", "אשלם בשבוע של פסח", "אשלם בשבוע וחצי",
    "אשלם בימים הקרובים",
])
def test_not_a_duration_stays_without_date(text):
    """ננעל שלא השתנה: אחרי המשך בא מגדיר («הקרוב», «של…», «וחצי») ⇒ לא ממציאים תאריך."""
    d = _d(text)
    assert d.intent == Intent.PROMISE
    assert d.promise_date is None


def test_next_week_unchanged():
    assert str(_d("אשלם בשבוע הבא").promise_date) == "2026-11-19"


@pytest.mark.parametrize("text", ["אשלם ב-3 תשלומים", "אשלם בשלושה תשלומים", "אשלם ביומיים, בשני תשלומים"])
def test_installments_unchanged(text):
    assert _d(text).intent == Intent.PLAN_REQUEST


def test_past_and_refusal_unchanged():
    assert _d("שילמתי בשבוע").intent == Intent.PAID_CLAIM
    assert _d("לא אשלם בשבוע").intent == Intent.DISPUTE
    assert _d("לא אשלם בשבוע").promise_date is None
