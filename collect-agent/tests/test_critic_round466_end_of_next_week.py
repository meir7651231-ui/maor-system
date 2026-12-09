"""מבקר סבב 466 · ZZZZZZZZ ✓ (מנוע a99cffd0: מילת הסרה כפסוקית גוברת על הבטחה; «cancel my order», «end of month»,
«I quit», «end of story», «cancel that», «בלי הודעות של בוט, רק בן אדם» — לא הסרה; עומד). AAAAAAAAA עדיין פתוח.
תחום חדש — מועד הבטחה:
BBBBBBBBB — «אשלם בסוף השבוע הבא» / «I'll pay end of next week» ⇒ promise_date = **ראשון** של השבוע הבא (כמו «שבוע
הבא» לבד; ה«סוף» נבלע) ⇒ התזכורת חוזרת ב-14.12 — ארבעה ימים לפני המועד שהלקוח התחייב אליו (חמישי-שישי 17–18.12). ביום
חמישי 10.12 זה 3 ימים אחרי ההבטחה ו-4–5 ימים לפני המועד האמיתי. מנהל 263 כבר קבע ש«באמצע / במהלך השבוע הבא» = מעורפל,
ו-`_next_weekday_he` מתעד: ניחוש מוקדם מהמועד = טעות בטוחה-בעצמה ⇒ מעורפל.
בעלים: גבי מנוע · `app/conversation.py` → `_promise_date_he` («(?:בשבוע הבא|שבוע הבא)» ⇒ `_next_weekday(today, 6)`)
+ האנגלית (`\\bnext\\s+week\\b`).
הצעה: «סוף השבוע הבא» / «end of next week» ⇒ חמישי של השבוע הבא, או מעורפל (vague_date) כמו «באמצע».
בקרה: «אשלם בשבוע הבא» ⇒ ראשון 13.12 (ההכרעה הקיימת).
"""
from datetime import date

import pytest

from app.conversation import Context, OwnerPolicy, respond

TODAY = date(2026, 12, 7)   # יום שני
CTX = Context(today=TODAY, business="סטודיו נוגה", customer_name="דנה לוי",
              payment_link="https://pay.example/x", policy=OwnerPolicy(approval_mode="safe_auto"))


@pytest.mark.xfail(strict=True, reason="BBBBBBBBB: «סוף השבוע הבא» ⇒ ראשון של השבוע הבא, תזכורת לפני המועד")
@pytest.mark.parametrize("text", ["אשלם בסוף השבוע הבא", "I'll pay end of next week"])
def test_end_of_next_week_not_its_sunday(text):
    d = respond(text, CTX)
    assert d.promise_date is None and "vague_date" in d.tags or (d.promise_date or TODAY) >= date(2026, 12, 17)


def test_control_next_week_is_sunday():
    assert respond("אשלם בשבוע הבא", CTX).promise_date == date(2026, 12, 13)
