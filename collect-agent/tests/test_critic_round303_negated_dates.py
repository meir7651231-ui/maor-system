"""מבקר סבב 303 (גבי מנוע): שלילת מועד כללית — תיקון 302 (מנהל 484) כיסה רק «עכשיו/היום».

נבדק [מאומת], 25.3.2027, הלקוח במצב «עד מתי?»:
  ✓ אימות 302: «לא עכשיו»/«לא היום»/«not today» ⇒ לא היום; «אני לא יכולה עכשיו, רק ב-15» ⇒ 15.4.
    לא נשבר: «אשלם היום», «עכשיו אני משלמת», «עוד היום», «I'll pay today», «לא, אשלם היום», «אם לא היום אז מחר».
  ✓ «לא עד סוף החודש» ⇒ 31.3 (= «לא לפני סוף החודש» — נכון).
  🟠 G · app/conversation.py → _extract_date_core / _extract_date_en: שלילה לפני כל מועד אחר נבלעת.
    «לא מחר», «לא היום ולא מחר», «not tomorrow» ⇒ 26.3; «לא מחרתיים» ⇒ 27.3; «לא בעוד שבוע» ⇒ 1.4;
    «לא ביום ראשון» / «לא בשבוע הבא» ⇒ 28.3; «לא ב-15 לחודש» / «not on the 15th» ⇒ 15.4 — כולם
    «רשמנו שהתשלום צפוי עד <בדיוק המועד שהלקוח שלל>». והמועד השלול גובר על החלופה: «לא מחר, רק ביום ראשון»
    / «not tomorrow, Monday» ⇒ 26.3 (לא 28.3 / 29.3).
  🟡 «לא ב-15, רק ב-20», «לא ב-15 אלא ב-20», «לא היום אלא ב-15» ⇒ UNKNOWN (כרטיס לבעלים) במקום החלופה — בטוח, לא חכם.
"""
from __future__ import annotations

from dataclasses import replace
from datetime import date

import pytest

from app.conversation import respond
from evals.harness import build_ctx

TODAY = date(2027, 3, 25)


def _d(text: str):
    r = respond(text, replace(build_ctx({"state": "awaiting_date"}), today=TODAY))
    return r.requested_date or r.promise_date


def test_302_fixed_and_positives_control():
    assert _d("לא עכשיו") != TODAY and _d("אשלם היום") == TODAY
    assert _d("אני לא יכולה עכשיו, רק ב-15") == date(2027, 4, 15)
    assert _d("לא עד סוף החודש") == date(2027, 3, 31)


@pytest.mark.xfail(strict=True, reason="סבב 303 G: מועד שלול נרשם כהבטחה")
@pytest.mark.parametrize(("text", "negated"), [
    ("לא מחר", date(2027, 3, 26)), ("לא היום ולא מחר", date(2027, 3, 26)), ("not tomorrow", date(2027, 3, 26)),
    ("לא מחרתיים", date(2027, 3, 27)), ("לא בעוד שבוע", date(2027, 4, 1)), ("לא ביום ראשון", date(2027, 3, 28)),
    ("לא ב-15 לחודש", date(2027, 4, 15)), ("not on the 15th", date(2027, 4, 15)),
])
def test_negated_date_not_recorded(text, negated):
    assert _d(text) != negated


@pytest.mark.xfail(strict=True, reason="סבב 303 G: המועד השלול גובר על החלופה")
@pytest.mark.parametrize(("text", "want"), [
    ("לא מחר, רק ביום ראשון", date(2027, 3, 28)),
    ("not tomorrow, Monday", date(2027, 3, 29)),
])
def test_negated_date_does_not_override_alternative(text, want):
    assert _d(text) == want
