"""מנהל 1040 · מבקר 852 נסגר: משך בשעות מעל 24 ⇒ היום + שעות // 24 (היה: היום).

«תוך 48 שעות» ⇒ 10.11, «בעוד 30 שעות» ⇒ 9.11, «within 72 hours» ⇒ 11.11. עד 24 שעות ⇒ היום (ללא שינוי).
שאלה באנגלית, שלילה, ו«לפני 48 שעות» (עבר) ⇒ לא הופכים להבטחה עם תאריך.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize(("text", "want"), [
    ("אשלם תוך 36 שעות", "2026-11-09"), ("אשלם תוך כ-36 שעות", "2026-11-09"), ("אשלם עוד 48 שעות", "2026-11-10"),
    ("אשלם בעוד 96 שעות", "2026-11-12"), ("אשלם תוך 25 שעות", "2026-11-09"),
    ("I will pay in 72 hours", "2026-11-11"), ("I'll pay in the next 48 hrs", "2026-11-10"),
    ("I'll pay within about 30 hours", "2026-11-09"),
])
def test_over_a_day(text, want):
    assert str(_d(text).promise_date) == want


@pytest.mark.parametrize("text", ["אשלם תוך 24 שעות", "אשלם בעוד 12 שעות", "אשלם בעוד 8 שעות",
                                  "I'll pay within 24 hours", "I'll pay in 2 hours"])
def test_up_to_a_day_stays_today(text):
    assert str(_d(text).promise_date) == "2026-11-08"


@pytest.mark.parametrize("text", ["can I pay within 48 hours?", "לא אשלם תוך 48 שעות", "שילמתי לפני 48 שעות"])
def test_not_a_dated_promise(text):
    assert _d(text).promise_date is None
