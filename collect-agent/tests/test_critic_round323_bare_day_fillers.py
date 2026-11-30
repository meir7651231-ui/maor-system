"""מבקר סבב 323 (גבי מנוע): אימות 509 (לקסיקון שלילה אחד) + כיוון חיובי — שלילת-שווא?

נבדק [מאומת], 25.3.2027, «עד מתי?»:
  ✓ אימות 322 AA (מנהל 509): fuzz 0/208 (השער המלא רץ כבדיקה רגילה); evals.sequences 100%, harness 0 הפרות.
  ✓ כיוון חיובי — 21 תבניות «מסוכנות» × 8 ביטויים = 168: **509 לא יצר אף שלילת-שווא** (אותן 32 החטאות בדיוק לפני
    ואחרי, נבדק מול 7bfcddb6). «אין בעיה מחר», «מחר בלי בעיה», «לא שכחתי, בשבוע הבא», «אין סיכוי שאשכח, אחרי פסח»…
    ⇒ מועד.
  ℹ️ «תפסיקו לשלוח, אשלם X» ⇒ הסרה (בטיחות גוברת — נכון). ℹ️ «אין לי כסף עכשיו, X» ⇒ קושי כלכלי + הצעת פריסה (X לא נרשם).
  🟡 BB · app/conversation.py → _bare_day / extract_date_ctx: «ב-15» לבד ו«רק ב-15» ⇒ 15.4, אבל כל מילה חיובית נוספת
    מפילה אותו ⇒ UNKNOWN + כרטיס לבעלים: «אין בעיה ב-15», «לא, ב-15», «ב-15 בטוח», «לא שכחתי, ב-15», «אצליח ב-15»,
    «ב-15 זה אפשרי», «בלי לחץ, ב-15» (17 מתוך 21 התבניות עם «ב-15»). הלקוחה ענתה בדיוק על «עד מתי?» ובעל העסק מקבל
    «לא זיהיתי». קיים לפני 509 (לא רגרסיה).
"""
from __future__ import annotations

from dataclasses import replace
from datetime import date

import pytest

from app.conversation import respond
from evals.harness import build_ctx

TODAY = date(2027, 3, 25)
D15 = date(2027, 4, 15)


def _d(text):
    r = respond(text, replace(build_ctx({"state": "awaiting_date"}), today=TODAY))
    return r.requested_date or r.promise_date


def test_bare_day_and_positive_fillers_on_other_expressions_control():
    assert _d("ב-15") == D15 and _d("רק ב-15") == D15
    assert _d("אין בעיה מחר") == date(2027, 3, 26) and _d("לא שכחתי, בשבוע הבא") == date(2027, 3, 28)


@pytest.mark.xfail(strict=True, reason="סבב 323 BB: «ב-15» + מילה חיובית ⇒ UNKNOWN")
@pytest.mark.parametrize("text", ["אין בעיה ב-15", "לא, ב-15", "ב-15 בטוח", "לא שכחתי, ב-15", "אצליח ב-15"])
def test_bare_day_with_positive_filler(text):
    assert _d(text) == D15
