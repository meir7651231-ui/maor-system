"""גבי מנוע · מבקר 466 BBBBBBBBB: «סוף השבוע הבא» / «end of next week» נבלע ל«שבוע הבא» ⇒ ראשון 13.12,
תזכורת ארבעה ימים לפני המועד שהלקוח התחייב אליו. עכשיו ⇒ חמישי 17.12; «שבוע הבא» לבדו נשאר ראשון,
«באמצע/סוף השבוע» (הנוכחי) נשארים מעורפלים."""
from datetime import date

import pytest

from app.conversation import Context, OwnerPolicy, respond

TODAY = date(2026, 12, 7)
CTX = Context(today=TODAY, business="סטודיו נוגה", customer_name="דנה לוי",
              payment_link="https://pay.example/x", policy=OwnerPolicy(approval_mode="safe_auto"))


@pytest.mark.parametrize("text", [
    "אשלם בסוף השבוע הבא", "אשלם עד סוף השבוע הבא", "אעביר לקראת סוף השבוע הבא",
    "I'll pay end of next week", "I'll pay at the end of next week", "will pay by the end of next week",
])
def test_end_of_next_week_is_thursday(text):
    assert respond(text, CTX).promise_date == date(2026, 12, 17)


@pytest.mark.parametrize("text,want", [
    ("אשלם בשבוע הבא", date(2026, 12, 17)), ("I'll pay next week", date(2026, 12, 17)),
    ("אשלם בסוף השבוע", date(2026, 12, 12)),  # מבקר 788: השבת הקרובה (היה None)
    ("אשלם באמצע השבוע הבא", None),
])
def test_controls_unchanged(text, want):
    assert respond(text, CTX).promise_date == want
