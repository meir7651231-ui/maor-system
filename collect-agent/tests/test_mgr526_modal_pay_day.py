"""מנהל 526 («הבא» של 525) — «אוכל לשלם ב-15» ⇒ הבטחה בלי מועד (שאלה חוזרת אחרי שהלקוח נקב ביום).

«אשלם ב-15» נפתר דרך `_bare_day` (פועל-הבטחה ב-`_BARE_LEAD_HE`), אבל מודאל + מקור («אוכל לשלם», «אני יכולה להעביר»)
לא היה ברשימה ⇒ fullmatch נכשל ⇒ PROMISE בלי מועד. נוסף צירוף צמוד מודאל+מקור; שלילה/תנאי/ספק לא מתאימים לכל-ההודעה.
"""
from __future__ import annotations

from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

TODAY = date(2027, 3, 25)
STATES = ["awaiting_date", "idle", "promised"]


def _r(text, state):
    return respond(text, replace(build_ctx({"state": state}), today=TODAY))


@pytest.mark.parametrize("state", STATES)
@pytest.mark.parametrize(("text", "day"), [
    ("אוכל לשלם ב-15", 15), ("אני יכולה לשלם ב-15", 15), ("יכול להעביר ב-15", 15),
    ("אני יכול לשלם את זה ב-15", 15), ("אוכל לשלם רק ב-15", 15), ("אוכל לשלם לכם ב-15", 15),
    ("נוכל לשלם בעשרים", 20), ("אנחנו יכולים להעביר ב-20", 20), ("אני מסוגלת לשלם ב-18", 18),
    ("אוכל לסדר את החוב ב-12", 12),
])
def test_modal_pay_day_resolves(text, day, state):
    r = _r(text, state)
    assert r.intent == Intent.PROMISE
    assert r.requested_date == date(2027, 4, day)


@pytest.mark.parametrize("state", STATES)
@pytest.mark.parametrize("text", ["אוכל לשלם ב-15", "נוכל לשלם בעשרים"])
def test_same_as_plain_promise_verb(text, state):
    """אותה תוצאה כמו «אשלם ב-…» (כולל תקרת המדיניות על promise_date)."""
    a = _r(text, state)
    b = _r("אשלם " + text.split(" ", 2)[-1], state)
    assert (a.intent, a.requested_date, a.promise_date) == (b.intent, b.requested_date, b.promise_date)


@pytest.mark.parametrize("state", STATES)
@pytest.mark.parametrize("text", [
    "לא אוכל לשלם ב-15", "לא בטוח שאוכל לשלם ב-15", "אני לא יכולה לשלם ב-15", "אם אוכל לשלם ב-15",
    "אוכל לשלם ב-3 תשלומים", "אוכל לשלם ב-500", "אוכל לשלם 500",
])
def test_negation_condition_amount_untouched(text, state):
    r = _r(text, state)
    assert r.requested_date is None and r.promise_date is None


def test_source_guard():
    src = (Path(__file__).resolve().parents[1] / "app" / "conversation.py").read_text(encoding="utf-8")
    assert "מנהל 526" in src and "(?:לשלמ|להעביר|לסדר|להסדיר|לסגור|להפקיד)" in src
