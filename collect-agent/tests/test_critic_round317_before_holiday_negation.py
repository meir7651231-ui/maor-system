"""מבקר סבב 317 (גבי מנוע): «עד/לפני <חג>» (מנהל 502) — שלילה אחרי הביטוי הופכת את המשמעות (משפחת E/F/G).

נבדק [מאומת], 25.3.2027 (פסח 22.4), «עד מתי?»:
  ✓ מנהל 501: אחרי API⇒CSV שורת קובץ פתוחה על חשבונית שהמקור הקודם סגר נפתחת עם כרטיס
    `csv_reopened`; 492/497 ירוקים (11/11).
  ✓ 502: «אשלם לפני פסח» / «עד פסח» / «by Passover» / «עד ערב פסח» ⇒ «עד ערב פסח (21.4)»; «לא לפני פסח», «לא אוכל
    לשלם לפני פסח», «לא עד פסח, אחרי» ⇒ שאלה (שלילה **לפני** הביטוי — מכוסה); «שילמתי לפני פסח» ⇒ טענת תשלום.
  🟠 X · app/conversation.py → «עד/לפני <חג>» (502): שלילה **אחרי** הביטוי לא נבדקת —
    «לפני פסח לא אוכל», «before Passover is impossible» ⇒ «רשמנו שהתשלום צפוי עד ערב פסח (21.4)» — ההפך ממה שנאמר.
    וגם במסלול «אחרי»: «אחרי פסח לא אוכל» ⇒ «אחרי פסח (עד 5.5)».
    (למועדים רגילים 487 כבר מכסה: «מחר לא אוכל», «ב-15 לא אוכל» ⇒ לא מועד.)
  🟡 «לפני פסח שעבר» (אזכור עבר) ⇒ «עד ערב פסח 21.4» — הבטחה לעתיד.
  ℹ️ «לפני פסח או אחרי» ⇒ 21.4 (דו-משמעי — בדוק ואשר מכסה).
"""
from __future__ import annotations

from dataclasses import replace
from datetime import date

import pytest

from app.conversation import respond
from evals.harness import build_ctx

TODAY = date(2027, 3, 25)
EREV = date(2027, 4, 21)


def _d(text):
    r = respond(text, replace(build_ctx({"state": "awaiting_date"}), today=TODAY))
    return r.requested_date or r.promise_date


def test_before_holiday_positive_and_leading_negation_control():
    assert _d("אשלם לפני פסח") == EREV and _d("by Passover") == EREV
    # מנהל 519: «לא לפני פסח» (שלילה צמודה) = מהחג והלאה ⇒ כמו «אחרי פסח» (5.5) — לא ערב החג.
    # מנהל 523: גם השלילה הרחוקה («לא אוכל לשלם לפני פסח») = מהחג והלאה (5.5) — לעולם לא ערב החג (היה: שאלה).
    assert _d("לא לפני פסח") == date(2027, 5, 5) and _d("לא אוכל לשלם לפני פסח") == date(2027, 5, 5)


@pytest.mark.parametrize(("text", "wrong"), [("לפני פסח לא אוכל", EREV), ("before Passover is impossible", EREV),
                                           ("אחרי פסח לא אוכל", date(2027, 5, 5))])
def test_trailing_negation_not_recorded(text, wrong):
    assert _d(text) != wrong


def test_last_years_holiday_is_not_a_promise():
    assert _d("לפני פסח שעבר") != EREV
