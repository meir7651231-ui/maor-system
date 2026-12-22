"""מבקר 745 · LLLLLLLLLLLLLLLLLLL 🟠: «אשלם בשבוע הבא» ⇒ promise_date = יום ראשון הבא, והתזכורת חוזרת ביום שני.

היום (בהקשר הבדיקה) = יום ראשון 8.11.2026. «אשלם בשבוע הבא» / «I'll pay next week» / «I'll pay sometime next week»
מתפרשים כ«עד יום ראשון 15.11» — היום הראשון של השבוע שהלקוח/ה נתן/ה כולו. ההשהיה נגמרת ב-16.11, כך שבאמצע השבוע
שהובטח הלקוח/ה מקבל/ת תזכורת (ובעקבות 18858748 — «ציינת שתוכל/י לשלם עד 16.11», וכן ממצא 743). המנוע עצמו יודע
ש«סוף השבוע הבא» = חמישי 19.11; «במהלך השבוע הבא» נתפס כעמום. «בשבוע הבא» הוא כל השבוע, לא תחילתו.
בקרות: «I'll pay by next week» / «אשלם עד שבוע הבא» ⇒ 15.11 (לפני השבוע — נכון); «by the end of next week» ⇒ 19.11.
לא נרשם: «אשלם בסוף השבוע» ⇒ בלי תאריך מול «I'll pay this weekend» ⇒ 14.11; «I'll pay end of month» ⇒ בלי תאריך
מול «אשלם בסוף החודש» ⇒ 30.11 — אי-סימטריה עברית/אנגלית, שאלה ולא ממצא.
"""
from datetime import date

import pytest

from app.conversation import respond
from evals.harness import build_ctx

DURING_NEXT_WEEK = ["אשלם בשבוע הבא", "I'll pay next week", "I'll pay sometime next week", "אשלם בשבוע הבא בעזרת השם"]
CONTROLS = [("I'll pay by next week", date(2026, 11, 15)), ("אשלם עד שבוע הבא", date(2026, 11, 15)),
            ("I'll pay by the end of next week", date(2026, 11, 19))]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="LLLLLLLLLLLLLLLLLLL: «אשלם בשבוע הבא» ⇒ עד ראשון 15.11, תזכורת ביום שני")
@pytest.mark.parametrize("text", DURING_NEXT_WEEK)
def test_next_week_covers_the_week(text):
    d = _d(text)
    assert d.promise_date is not None and d.promise_date >= date(2026, 11, 19), (d.promise_date, d.tags)


@pytest.mark.parametrize("text,expected", CONTROLS)
def test_control_by_next_week_and_end_of_next_week(text, expected):
    assert _d(text).promise_date == expected
