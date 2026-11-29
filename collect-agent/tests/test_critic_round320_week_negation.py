"""מבקר סבב 320 (גבי מנוע): «השבוע לא, …» (מנהל 504/505) — היחידה שאחרי השלילה.

נבדק [מאומת], 25.3.2027 (חמישי), «עד מתי?»:
  ✓ «השבוע לא, שבוע הבא כן» / «can't pay this week, next week» / «not this week, maybe next week» ⇒ 28.3;
    «not this week, next month» / «אשלם בחודש הבא» ⇒ 10.4; «השבוע לא, בעוד שבועיים» ⇒ 8.4;
    «לא השבוע ולא בשבוע הבא» / «השבוע לא אוכל וגם לא בשבוע הבא» ⇒ כרטיס (לא מועד).
  🟡 Z1 · app/conversation.py (505 — היחידה מפסוקית השלילה): בעברית «השבוע לא, החודש הבא» / «לא השבוע, החודש הבא» /
    «השבוע לא, בחודש הבא» ⇒ 28.3 («שבוע הבא») — הלקוחה אמרה חודש הבא; באנגלית אותו משפט ⇒ 10.4. התזכורת חוזרת
    שבועיים לפני המועד שנקבה.
  🟡 Z2 · «next week no, this week yes» ⇒ 28.3 — נרשם בדיוק השבוע שנשלל (במקום השבוע הנוכחי / שאלה).
"""
from __future__ import annotations

from dataclasses import replace
from datetime import date

import pytest

from app.conversation import respond
from evals.harness import build_ctx

TODAY = date(2027, 3, 25)
NEXT_WEEK = date(2027, 3, 28)


def _d(text):
    r = respond(text, replace(build_ctx({"state": "awaiting_date"}), today=TODAY))
    return r.requested_date or r.promise_date


def test_week_negation_positives_control():
    assert _d("השבוע לא, שבוע הבא כן") == NEXT_WEEK
    assert _d("not this week, next month") == date(2027, 4, 10)
    assert _d("לא השבוע ולא בשבוע הבא") is None


@pytest.mark.xfail(strict=True, reason="סבב 320 Z1: «השבוע לא, החודש הבא» ⇒ שבוע הבא")
@pytest.mark.parametrize("text", ["השבוע לא, החודש הבא", "לא השבוע, החודש הבא", "השבוע לא, בחודש הבא"])
def test_hebrew_next_month_after_week_negation(text):
    d = _d(text)
    assert d is not None and d >= date(2027, 4, 1)


@pytest.mark.xfail(strict=True, reason="סבב 320 Z2: «next week no, this week yes» ⇒ השבוע שנשלל")
def test_negated_next_week_not_recorded():
    assert _d("next week no, this week yes") != NEXT_WEEK
