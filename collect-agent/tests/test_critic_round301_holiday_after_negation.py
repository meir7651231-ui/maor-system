"""מבקר סבב 301 (גבי מנוע): גבולות «אחרי <חג>» (מנהל 481) — שלילה הופכת את המשמעות.

נבדק [מאומת], הלקוח במצב «עד מתי?», 25.3.2027 (פסח 22.4–28.4):
  ✓ «אשלם אחרי פסח» / «אחרי הפסח» ⇒ 5.5 + «בדוק ואשר»; «אחרי החג» בחול המועד ⇒ 5.5; בדצמבר ⇒ מעורפל (חנוכה לא
    בטבלה); ב-8.2029 «אחרי החגים» ⇒ מעורפל (הטבלה נגמרת) — לא תאריך מומצא; תאריך מפורש באותה הודעה גובר.
  ✓ «שילמתי אחרי פסח» ⇒ טענת תשלום (לא הבטחה).
  🟠 E · app/conversation.py → holiday_after: הביטוי נתפס גם כשהוא בשלילה. «אשלם לפני פסח, לא אחרי פסח»,
    «לא אחרי פסח, אני אשלם השבוע», «אי אפשר אחרי פסח» ⇒ «רשמנו שהתשלום צפוי אחרי פסח (עד יום רביעי 5.5)»
    — ההפך ממה שהלקוח אמר, בתשובה שנשלחת אליו ובכרטיס לבעל העסק. צפוי: לא לפתור (מעורפל/שאלה) כשיש שלילה.
  ℹ️ «האם אפשר אחרי פסח?» (שאלה) ⇒ «רשמנו…» — סביר כי המועד עובר «בדוק ואשר».
  ℹ️ «אחרי פסח» כהודעה ראשונה (IDLE) ⇒ כרטיס «לא זיהיתי» — עקבי עם «בשבוע הבא» ב-IDLE.
"""
from __future__ import annotations

from dataclasses import replace
from datetime import date

import pytest

from app.conversation import respond
from evals.harness import build_ctx

TODAY = date(2027, 3, 25)
PESACH = date(2027, 4, 22)


def _ask(text: str):
    return respond(text, replace(build_ctx({"state": "awaiting_date"}), today=TODAY))


def test_after_pesach_resolves_control():
    r = _ask("אשלם אחרי פסח")
    assert (r.requested_date or r.promise_date) >= PESACH and "אחרי פסח" in r.reply


@pytest.mark.parametrize("text", ["אשלם לפני פסח, לא אחרי פסח", "לא אחרי פסח, אני אשלם השבוע", "אי אפשר אחרי פסח"])
def test_negated_after_holiday_not_recorded_as_after(text):
    r = _ask(text)
    d = r.requested_date or r.promise_date
    assert (d is None or d < PESACH) and "אחרי פסח" not in (r.reply or "")


@pytest.mark.parametrize("text", ["לא, אחרי פסח", "לא אוכל לשלם עד אחרי פסח", "רק אחרי פסח", "אי אפשר השבוע, אחרי פסח",
                                  "I'll pay after Passover"])
def test_real_after_holiday_still_resolves(text):
    """גבי מנוע 301: הצמצום לא מאבד בקשות אמיתיות — שלילה שאינה צמודה / «לא,» כתשובה ⇒ עדיין «אחרי פסח»."""
    r = _ask(text)
    assert (r.requested_date or r.promise_date or date.min) >= PESACH, (text, r.reply)


@pytest.mark.parametrize("text", ["not after Passover, I'll pay this week", "I won't be after Passover"])
def test_negated_after_holiday_en(text):
    r = _ask(text)
    d = r.requested_date or r.promise_date
    assert d is None or d < PESACH, (text, r.reply)
