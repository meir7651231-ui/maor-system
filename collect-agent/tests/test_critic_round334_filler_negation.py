"""מבקר סבב 334 (גבי מנוע): מילות מילוי בתוך שלילה, ושלילת-שווא במילים חיוביות.

נבדק [מאומת], 25.3.2027, «עד מתי?»:
  ✓ מנהל 523: «לא אוכל לשלם לפני פסח» ⇒ 5.5 (היה שאלה); «לא אוכל בשום מקרה לשלם לפני פסח» / «אין סיכוי שאספיק לשלם לפני
    פסח» / «לא נראה לי שאצליח…» ⇒ שאלה (בטוח). מנהל 524: pytest מלא 478⇒409 שנ׳ (`with api:`) — ℹ️ 333 נסגר.
  🟠 JJ · app/conversation.py (לקסיקון השלילה 509, «X זה לא יקרה»): מילת מילוי בתוך הביטוי
    שוברת אותו — «X זה **פשוט** לא יקרה» ⇒ X נרשם כהבטחה ב«מחר» (26.3), «בשבוע הבא» (28.3), «אחרי פסח» (5.5),
    «לפני פסח» (21.4). קיים לפני 523. שער ה-fuzz של 322 כולל «{e} זה לא יקרה» אבל לא מילות מילוי (פשוט/באמת/ממש/כנראה).
  🟡 KK שלילת-שווא: «אוכל בלי בעיה לשלם לפני פסח», «אין לי שום בעיה לשלם לפני פסח», «לא אשכח לשלם לפני פסח» — וכן אותם
    ניסוחים עם «ב-15» ⇒ אין מועד (שאלה חוזרת), בעוד שעם «מחר»/«בשבוע הבא»/«אחרי פסח» ⇒ מועד. קיים לפני 523.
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


def test_523_and_plain_trailing_negation_control():
    assert _d("לא אוכל לשלם לפני פסח") == date(2027, 5, 5)
    assert _d("לפני פסח זה לא יקרה") is None and _d("אוכל בלי בעיה לשלם מחר") == date(2027, 3, 26)


@pytest.mark.xfail(strict=True, reason="סבב 334 JJ: «X זה פשוט לא יקרה» ⇒ X נרשם")
@pytest.mark.parametrize(("text", "negated"), [
    ("מחר זה פשוט לא יקרה", date(2027, 3, 26)), ("בשבוע הבא זה פשוט לא יקרה", date(2027, 3, 28)),
    ("אחרי פסח זה פשוט לא יקרה", date(2027, 5, 5)), ("לפני פסח זה פשוט לא יקרה", date(2027, 4, 21)),
])
def test_filler_inside_trailing_negation(text, negated):
    assert _d(text) != negated


@pytest.mark.xfail(strict=True, reason="סבב 334 KK: «בלי בעיה»/«אין בעיה»/«לא אשכח» + לפני פסח / ב-15 ⇒ אין מועד")
@pytest.mark.parametrize(("text", "want"), [
    ("אוכל בלי בעיה לשלם לפני פסח", date(2027, 4, 21)), ("לא אשכח לשלם לפני פסח", date(2027, 4, 21)),
    ("אין לי שום בעיה לשלם ב-15", date(2027, 4, 15)),
])
def test_positive_with_negative_words(text, want):
    assert _d(text) == want
