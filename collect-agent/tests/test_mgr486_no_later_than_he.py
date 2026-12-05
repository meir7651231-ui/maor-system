"""מנהל 486 (מבקר 304🟡): «לא יאוחר מה-15» / «לא אחרי ה-15» = «עד ה-15» (כמו «no later than the 15th»).

רק כשאחרי «לא יאוחר/אחרי» בא פותח-ביטוי-מועד; «לא אחרי פסח» (שלילה, מבקר 301 E), «לא, ב-15»
וסכומים («לא יאוחר מ-500 שקל») לא נוגעים.
"""
from __future__ import annotations

from dataclasses import replace
from datetime import date

import pytest

from app.conversation import Intent, normalize, respond
from evals.harness import build_ctx

TODAY = date(2027, 3, 25)


def _r(t):
    return respond(t, replace(build_ctx({"state": "awaiting_date"}), today=TODAY))


def _d(t):
    r = _r(t)
    return r.requested_date or r.promise_date


@pytest.mark.parametrize("text,want", [
    ("לא יאוחר מה-15", date(2027, 4, 15)),
    ("לא אחרי ה-15", date(2027, 4, 15)),
    ("אשלם לא יאוחר מה-15", date(2027, 4, 15)),
    ("לא יאוחר מ-15", date(2027, 4, 15)),
    ("אשלם לא יאוחר מ-20 לחודש", date(2027, 4, 20)),
    ("ולא יאוחר מה-15", date(2027, 4, 15)),
    ("לא יאוחר ממחר", date(2027, 3, 26)),
    ("לא יאוחר מיום ראשון", date(2027, 3, 28)),
    ("לא יאוחר מסוף החודש", date(2027, 3, 31)),
    ("לא יותר מאוחר מה-15", date(2027, 4, 15)),
    ("לא יאוחר מ-15.4", date(2027, 4, 15)),
    ("no later than the 15th", date(2027, 4, 15)),
])
def test_no_later_than_is_until(text, want):
    assert _d(text) == want
    assert _r(text).intent == Intent.PROMISE


# מנהל 521 (מבקר 331🟡): «לא לפני ה-15» יצא מכאן — עכשיו «ב-15» (tests/test_mgr521_not_before_date.py)
@pytest.mark.parametrize("text", ["לא אחרי פסח", "לא יאוחר מ-500 שקל"])
def test_untouched(text):
    assert normalize(text).startswith("לא")
    assert _d(text) is None


def test_answer_no_comma_is_not_rewritten_but_is_a_date():
    """«לא, ב-15» — 486 לא משכתב (פסיק = מילת-תשובה); מאז מנהל 511 (מבקר 304🟡/323🟡 BB) ⇒ 15.4 ולא כרטיס."""
    assert normalize("לא, ב-15").startswith("לא")
    assert _d("לא, ב-15") == date(2027, 4, 15)


def test_negations_485_still_hold():
    assert _d("לא מחר") is None
    assert _d("לא מחר, רק ביום ראשון") == date(2027, 3, 28)
    assert _d("לא עד סוף החודש") == date(2027, 3, 31)
