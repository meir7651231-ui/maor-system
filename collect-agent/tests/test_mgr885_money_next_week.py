"""מנהל 885 (מבקר 666 KKKKKKKKKKKKKKKK 🟠, רגרסיה של 883): «בשבוע הבא יהיה לי כסף, אשלם ביום שלישי» נרשם ליום
שלישי של **השבוע** — תזכורת לפני שללקוח יש כסף. 883 דילג על כל פסוקית «שבוע הבא + יש/יהיה» כאירוע; עכשיו פסוקית
שבה הכסף עצמו מגיע («יהיה לי כסף», «יש לנו את הכסף», «תהיה לי המשכורת») מחזירה את היום לשבוע הבא.
«ביום רביעי בשבוע שאחריו» אחרי «שבוע הבא» ⇒ השבוע שאחרי השבוע הבא (25.11; תקרת ההבטחה מקצרת ל-22.11).
היום ראשון 8.11.2026."""
from datetime import date

import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"})).promise_date


@pytest.mark.parametrize("text,expected", [
    ("בשבוע הבא יהיה לי כסף, אשלם ביום שלישי", date(2026, 11, 17)),
    ("רק בשבוע הבא יהיה לי כסף, אשלם ביום רביעי", date(2026, 11, 18)),
    ("בשבוע הבא יהיה לנו את הכסף, נשלם ביום חמישי", date(2026, 11, 19)),
    ("בשבוע הבא יש לי כסף אז אשלם ביום שני", date(2026, 11, 16)),
    ("בשבוע הבא תהיה לי המשכורת, אשלם ביום שלישי", date(2026, 11, 17)),
])
def test_money_arrives_next_week_weekday_is_next_week(text, expected):
    assert _d(text) == expected


@pytest.mark.parametrize("text", ["בשבוע הבא יש לי חתונה, אז אשלם ביום רביעי בשבוע שאחריו",
                                  "בשבוע הבא אני בחופשה, אשלם ביום שני בשבוע שלאחר מכן"])
def test_week_after_next_week_is_not_this_week(text):
    assert _d(text) >= date(2026, 11, 22)


@pytest.mark.parametrize("text,expected", [
    # בקרות 883: אירוע בשבוע הבא לא דוחה את היום
    ("בשבוע הבא יש לי חתונה אז אשלם ביום רביעי", date(2026, 11, 11)),
    ("בשבוע הבא יהיה לי יום הולדת, אשלם ביום שלישי", date(2026, 11, 10)),
    # בקרות 881
    ("אשלם ביום שלישי, לא השבוע אלא בשבוע הבא", date(2026, 11, 17)),
    ("אשלם ביום שלישי", date(2026, 11, 10)),
    # הכסף מגיע השבוע / בלי «שבוע הבא» קודם — ללא שינוי
    ("השבוע יהיה לי כסף, אשלם ביום שלישי", date(2026, 11, 10)),
    ("אשלם ביום רביעי בשבוע שאחריו", date(2026, 11, 11)),
])
def test_controls_unchanged(text, expected):
    assert _d(text) == expected


def test_end_to_end_money_next_week(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "רק בשבוע הבא יהיה לי כסף, אשלם ביום רביעי")
    body = svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]
    assert "18.11" in body and "11.11" not in body
