"""מנהל 484 (מבקר 302🟠 F): «עכשיו/היום/כרגע» בשלילה צמודה אינם מועד תשלום.

«לא עכשיו» / «לא היום» / «אין לי עכשיו» / «not today» במצב «עד מתי?» נרשמו «צפוי עד [היום]» ⇒ תזכורת מחר,
והמועד השלול גבר על מועד אמיתי באותה הודעה. עכשיו: נמחקים לפני החילוץ; מועד אחר נלקח, ואם אין — שאלה.
"""
from __future__ import annotations

from dataclasses import replace
from datetime import date

import pytest

from app.conversation import extract_date, respond
from evals.harness import build_ctx

TODAY = date(2027, 3, 25)


def _r(text: str, state: str = "awaiting_date"):
    return respond(text, replace(build_ctx({"state": state}), today=TODAY))


def _d(text: str):
    r = _r(text)
    return r.requested_date or r.promise_date


@pytest.mark.parametrize("text", [
    "לא עכשיו", "לא היום", "אין לי עכשיו", "not today", "not now", "can't today", "I can't pay it today",
    "כרגע לא", "היום אני לא יכולה", "עכשיו זה לא", "לא כרגע", "אני לא יכול לשלם היום", "today is not possible",
])
def test_negated_now_never_today(text):
    assert _d(text) != TODAY


@pytest.mark.parametrize(("text", "want"), [
    ("אני לא יכולה עכשיו, רק ב-15", date(2027, 4, 15)),
    ("לא היום, אחרי פסח", date(2027, 5, 5)),
    ("עכשיו אין לי, אחרי פסח", date(2027, 5, 5)),
    ("לא היום, מחר", date(2027, 3, 26)),
    ("לא עכשיו, אשלם היום בערב", TODAY),
    ("not today, tomorrow", date(2027, 3, 26)),
    ("can't now, I'll pay on friday", date(2027, 3, 26)),
])
def test_real_date_wins_over_negated_now(text, want):
    assert _d(text) == want


@pytest.mark.parametrize("text", [
    "אשלם היום", "אעביר עכשיו", "לא בעיה אשלם היום", "היום", "עכשיו", "I will pay today",
])
def test_positive_now_untouched(text):
    d, _ = extract_date(text, TODAY)
    assert d == TODAY


def test_absent_today_still_takes_promised_day():
    assert _d("אני לא במשרד היום אבל אשלם ב-30") == date(2027, 3, 30)


def test_source_guard_strip_called_in_core_and_ctx():
    import inspect

    import app.conversation as c
    assert "_strip_neg_now(" in inspect.getsource(c._extract_date_core)
    assert "_strip_neg_now(" in inspect.getsource(c.extract_date_ctx)
