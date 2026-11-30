"""מבקר סבב 331 (גבי מנוע): «לא לפני X» (מנהל 519) — גבולות.

נבדק [מאומת], 25.3.2027, «עד מתי?»:
  ✓ אימות 330 FF (מנהל 520): בעסק CSV — /dashboard, /owner/inbox, /conversation/drafts בלי «חשבונית ירוקה» (סריקת AST של
    app/: כל מחרוזת «חשבונית ירוקה» שמגיעה לבעלים עוברת דרך מילון המקור; ℹ️ /export הגולמי שומר את הנוסח המקורי).
  ✓ 519: «לא לפני פסח»/«not before Passover»/«לא לפני החגים» ⇒ 5.5; «לא לפני פסח שעבר» ⇒ לא מועד; «not before Passover,
    maybe never» ⇒ לא מועד; «לא לפני פסח אין לי» ⇒ לא מועד; «לא לפני מחר» ⇒ 26.3.
  🟡 GG «לא לפני פסח ולא אחרי» (סירוב — לא לפני ולא אחרי) ⇒ «אחרי פסח (5.5)».
  🟡 «לא לפני ה-15» / «לא לפני סוף החודש» ⇒ UNKNOWN (כרטיס), בעוד «not before the 15th» ⇒ 15.4 ו«לא לפני פסח» ⇒ 5.5 —
    אותו מבנה, תוצאה שונה לפי סוג הביטוי.
"""
from __future__ import annotations

from dataclasses import replace
from datetime import date

import pytest

from app.conversation import respond
from evals.harness import build_ctx

TODAY = date(2027, 3, 25)


def _d(text):
    r = respond(text, replace(build_ctx({"state": "awaiting_date"}), today=TODAY))
    return r.requested_date or r.promise_date


def test_not_before_holiday_control():
    assert _d("לא לפני פסח") == date(2027, 5, 5) and _d("not before the 15th") == date(2027, 4, 15)
    assert _d("לא לפני פסח שעבר") is None


@pytest.mark.xfail(strict=True, reason="סבב 331 GG: «לא לפני פסח ולא אחרי» ⇒ אחרי פסח")
def test_neither_before_nor_after_is_not_a_date():
    assert _d("לא לפני פסח ולא אחרי") is None


@pytest.mark.xfail(strict=True, reason="סבב 331: «לא לפני ה-15» ⇒ כרטיס, באנגלית ⇒ 15.4")
@pytest.mark.parametrize(("text", "want"), [
    ("לא לפני ה-15", date(2027, 4, 15)), ("לא לפני סוף החודש", date(2027, 3, 31)),
])
def test_hebrew_not_before_day(text, want):
    assert _d(text) == want
