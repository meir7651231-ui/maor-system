"""מנהל 521 (מבקר 331🟡 GG): «לא לפני <מועד>» — גבולות.

- «לא לפני ה-15» / «לא לפני סוף החודש» ⇒ היה כרטיס (UNKNOWN), בעוד «not before the 15th» ⇒ 15.4. עכשיו = «ב<מועד>».
- «לא לפני פסח ולא אחרי» / «neither before nor after Passover» = סירוב משני הצדדים ⇒ לא «אחרי פסח (5.5)», נשאר שאלה.
"""
from __future__ import annotations

from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest

from app.conversation import respond
from evals.harness import build_ctx

TODAY = date(2027, 3, 25)


def _r(text):
    return respond(text, replace(build_ctx({"state": "awaiting_date"}), today=TODAY))


def _d(text):
    r = _r(text)
    return r.requested_date or r.promise_date


@pytest.mark.parametrize(("text", "want"), [
    ("לא לפני ה-15", date(2027, 4, 15)),
    ("לא לפני 15", date(2027, 4, 15)),
    ("אשלם לא לפני ה-15 לחודש הבא", date(2027, 4, 15)),
    ("לא לפני סוף החודש", date(2027, 3, 31)),
    ("ולא לפני תחילת החודש הבא", date(2027, 4, 1)),
    ("not before the 15th", date(2027, 4, 15)),
])
def test_not_before_date_resolves(text, want):
    assert _d(text) == want


@pytest.mark.parametrize("text", [
    "לא לפני ה-15, אולי אף פעם", "לא לפני ה-15 שעבר", "לא לפני ה-15 אין לי",
])
def test_not_before_date_blocked(text):
    assert _d(text) is None


@pytest.mark.parametrize("text", [
    "לא לפני פסח ולא אחרי", "לא לפני פסח וגם לא אחרי", "לא לפני ולא אחרי פסח", "לא לפני או אחרי פסח",
    "neither before nor after Passover", "not before Passover nor after", "not before or after Passover",
])
def test_neither_before_nor_after_holiday(text):
    r = _r(text)
    assert _d(text) is None
    assert "אחרי פסח (עד" not in (r.reply or "")


@pytest.mark.parametrize(("text", "want"), [
    ("לא לפני פסח", date(2027, 5, 5)), ("not before Passover", date(2027, 5, 5)),
    ("אחרי פסח", date(2027, 5, 5)), ("after Passover", date(2027, 5, 5)),
    ("לא לפני מחר", date(2027, 3, 26)), ("לא אוכל לשלם לפני ה-15", date(2027, 4, 15)),
])
def test_unchanged_paths(text, want):
    assert _d(text) == want


def test_source_guard():
    src = Path(__file__).resolve().parents[1].joinpath("app", "conversation.py").read_text(encoding="utf-8")
    assert "_NOT_BEFORE_DATE_HE_RX.sub(" in src and "_HOLIDAY_NOR_AFTER_RX.match(" in src
