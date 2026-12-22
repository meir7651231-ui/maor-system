"""מבקר סבב 320 (גבי מנוע): «השבוע לא, …» (מנהל 504/505) — היחידה שאחרי השלילה.

נבדק [מאומת], 25.3.2027 (חמישי), «עד מתי?»:
  ✓ «השבוע לא, שבוע הבא כן» / «can't pay this week, next week» / «not this week, maybe next week» ⇒ 28.3;
    «not this week, next month» / «אשלם בחודש הבא» ⇒ 10.4; «השבוע לא, בעוד שבועיים» ⇒ 8.4;
    «לא השבוע ולא בשבוע הבא» / «השבוע לא אוכל וגם לא בשבוע הבא» ⇒ כרטיס (לא מועד).
  🟡 Z1 · app/conversation.py (505 — היחידה מפסוקית השלילה): בעברית «השבוע לא, החודש הבא» / «לא השבוע, החודש הבא» /
    «השבוע לא, בחודש הבא» ⇒ 28.3 («שבוע הבא») — הלקוחה אמרה חודש הבא; באנגלית אותו משפט ⇒ 10.4. התזכורת חוזרת
    שבועיים לפני המועד שנקבה.
  🟡 Z2 · «next week no, this week yes» ⇒ 28.3 — נרשם בדיוק השבוע שנשלל (במקום השבוע הנוכחי / שאלה).

תוקן במנהל 507: Z1 — «הבא» צמוד לשם עצם (_NOUN_NEXT_HE) לא מקבל את יחידת השלילה; Z2 — «no»/«nope» בסוף-פסוקית
אחרי ביטוי מועד = שלילה הפוכה (_NEG_REV_EN, כמו 487). «no problem/worries» לא נוגעים.
"""
from __future__ import annotations

from dataclasses import replace
from datetime import date

import pytest

from app.conversation import respond
from evals.harness import build_ctx

TODAY = date(2027, 3, 25)
NEXT_WEEK = date(2027, 4, 1)  # מבקר 745: «(ב)שבוע הבא» = במהלך השבוע ⇒ חמישי שלו (היה ראשון)


def _d(text):
    r = respond(text, replace(build_ctx({"state": "awaiting_date"}), today=TODAY))
    return r.requested_date or r.promise_date


def test_week_negation_positives_control():
    assert _d("השבוע לא, שבוע הבא כן") == NEXT_WEEK
    assert _d("not this week, next month") == date(2027, 4, 10)
    assert _d("לא השבוע ולא בשבוע הבא") is None


@pytest.mark.parametrize("text", ["השבוע לא, החודש הבא", "לא השבוע, החודש הבא", "השבוע לא, בחודש הבא"])
def test_hebrew_next_month_after_week_negation(text):
    d = _d(text)
    assert d is not None and d >= date(2027, 4, 1)


def test_negated_next_week_not_recorded():
    assert _d("next week no, this week yes") != NEXT_WEEK


@pytest.mark.parametrize("text", ["next week no", "next week nope, sorry", "tomorrow no"])
def test_postposed_no_blocks_date(text):
    assert _d(text) is None


@pytest.mark.parametrize("text", ["next week no problem", "next week, no problem", "next week, no worries"])
def test_no_problem_untouched(text):
    assert _d(text) == NEXT_WEEK


@pytest.mark.parametrize("text,want", [
    ("לא השבוע, הבא", NEXT_WEEK), ("לא החודש, הבא", date(2027, 4, 10)),
    ("not this week but next", NEXT_WEEK), ("השבוע לא, שבוע הבא כן", NEXT_WEEK),
    ("לא השבוע, החודש הבא", date(2027, 4, 10)),
])
def test_bare_next_still_works(text, want):
    assert _d(text) == want


def test_next_year_not_coerced_to_next_week():
    assert _d("השבוע לא, בשנה הבאה") != NEXT_WEEK
