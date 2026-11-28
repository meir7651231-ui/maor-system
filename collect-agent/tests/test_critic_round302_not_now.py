"""מבקר סבב 302 (גבי מנוע): «לא עכשיו» / «לא היום» במצב «עד מתי?» ⇒ ההבטחה נרשמת ל**היום**.

נבדק [מאומת], 25.3.2027, הלקוח במצב AWAITING_DATE:
  ✓ אימות 301: «לא אחרי פסח» ⇒ שאלה; «אשלם אחרי פסח, לא לפני» / «רק אחרי פסח» / «not now, after Passover» ⇒ 5.5.
  ✓ «לא היום, מחר» ⇒ 26.3. ✓ «אין לי כסף עכשיו, אחרי פסח» ⇒ קושי כלכלי (הצעת פריסה). ✓ ב-IDLE ⇒ כרטיס לבעלים.
  🟠 F · app/conversation.py → _extract_date_core: «עכשיו»/«היום»/«today» נתפסים כמועד גם בשלילה.
    «לא עכשיו», «לא היום», «אין לי עכשיו», «not today» ⇒ «רשמנו שהתשלום צפוי עד יום חמישי 25.3, ולא נשלח
    תזכורות עד אז» — ההשהיה נגמרת היום ותזכורת יוצאת מחר, אחרי שהלקוח אמר במפורש «לא עכשיו».
    וגרוע מזה: המועד השלול **גובר** על מועד אמיתי באותה הודעה — «אני לא יכולה עכשיו, רק ב-15» ⇒ 25.3 (לא 15.4);
    «לא היום, אחרי פסח» / «עכשיו אין לי, אחרי פסח» ⇒ 25.3 (לא «אחרי פסח»).
    צפוי: שלילה ⇒ «עכשיו/היום» אינו מועד; מועד אחר באותה הודעה נלקח, ואם אין — שאלה.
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


def test_not_today_tomorrow_control():
    assert _d("לא היום, מחר") == date(2027, 3, 26)
    assert _d("אשלם אחרי פסח, לא לפני") == date(2027, 5, 5)
    assert _d("לא אחרי פסח") is None


@pytest.mark.xfail(strict=True, reason="סבב 302 F: «לא עכשיו/לא היום» ⇒ הבטחה להיום")
@pytest.mark.parametrize("text", ["לא עכשיו", "לא היום", "אין לי עכשיו", "not today"])
def test_negated_now_is_not_today(text):
    assert _d(text) != TODAY


@pytest.mark.xfail(strict=True, reason="סבב 302 F: מועד שלול גובר על מועד אמיתי באותה הודעה")
@pytest.mark.parametrize(("text", "want"), [
    ("אני לא יכולה עכשיו, רק ב-15", date(2027, 4, 15)),
    ("לא היום, אחרי פסח", date(2027, 5, 5)),
    ("עכשיו אין לי, אחרי פסח", date(2027, 5, 5)),
])
def test_negated_now_does_not_override_real_date(text, want):
    assert _d(text) == want
