"""מבקר סבב 300 (גבי מנוע): ניסוחי מועד יחסיים לחג — «אחרי פסח», «אחרי סוכות», «אחרי החגים».

נבדק [מאומת], הלקוח במצב «עד מתי?» (AWAITING_DATE):
  ✓ תאריך מפורש ליד חג («ב-15 באפריל») ⇒ נרשם כרגיל.
  🟡 C · app/conversation.py → extract_date_ctx: מועד יחסי לחג לא מפוענח, אף שלוח החגים קיים ב-policy.HOLIDAYS.
    ב-25.3.2027: «אשלם אחרי פסח» ⇒ «עד איזה תאריך בערך יהיה נוח לכם?» — אותה שאלה שהלקוח בדיוק ענה עליה —
    וההשהיה היא 3 ימים (28.3), כלומר התזכורות חוזרות **לפני** פסח (22.4), בניגוד למה שהלקוח ביקש.
    «אמרתי כבר, אחרי פסח» ⇒ שוב אותה שאלה מילה במילה (עד max_bot_turns=4).
    כך גם «אחרי סוכות» / «אחרי החגים» ב-20.9.2027 (סוכות 16.10, שמיני עצרת 23.10).
    צפוי: מועד/השהיה לא לפני החג (למשל יום אחרי סוף החג), או לפחות שאלה שמכירה בתשובה.
  🟡 D · app/conversation.py → classify: «after the holidays» במצב AWAITING_DATE ⇒ UNKNOWN + כרטיס «לא זיהיתי»
    לבעל העסק, בעוד «אחרי החג» באותו מצב מזוהה כהבטחה.
"""
from __future__ import annotations

from dataclasses import replace
from datetime import date

import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _ask(text: str, today: date, **spec):
    return respond(text, replace(build_ctx({"state": "awaiting_date", **spec}), today=today))


def _hold(r):
    return r.requested_date or r.promise_date or r.pause_until


def test_explicit_date_near_holiday_control():
    assert _ask("אשלם ב-15 באפריל", date(2027, 3, 25)).promise_date is not None


@pytest.mark.xfail(strict=True, reason="סבב 300 C: «אחרי פסח/סוכות/החגים» ⇒ שאלה חוזרת + השהיה 3 ימים לפני החג")
@pytest.mark.parametrize(("text", "today", "not_before"), [
    ("אשלם אחרי פסח", date(2027, 3, 25), date(2027, 4, 22)),
    ("אמרתי כבר, אחרי פסח", date(2027, 3, 25), date(2027, 4, 22)),
    ("אשלם אחרי סוכות", date(2027, 9, 20), date(2027, 10, 16)),
    ("אשלם אחרי החגים", date(2027, 9, 20), date(2027, 10, 2)),
])
def test_holiday_relative_date_not_before_holiday(text, today, not_before):
    r = _ask(text, today, bot_turns=1)
    assert _hold(r) is not None and _hold(r) >= not_before


@pytest.mark.xfail(strict=True, reason="סבב 300 D: «after the holidays» במצב «עד מתי?» ⇒ UNKNOWN")
def test_english_after_the_holidays_is_a_promise():
    r = _ask("after the holidays", date(2027, 9, 20))
    assert r.intent != Intent.UNKNOWN
