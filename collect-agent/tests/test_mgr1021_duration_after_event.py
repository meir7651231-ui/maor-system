"""מנהל 1021 · מבקר 835 (YYYYYYYYYYYYYYYYYYYYYY, רגרסיה של 1019): משך + «אחרי / לאחר <אירוע>» לא מקבל תאריך שנספר מהיום.

1019 שכתב «אשלם בשבוע» ל«תוך שבוע». כשאחרי המשך בא «אחרי החג» / «אחרי המשכורת», המשך נמדד מהאירוע ולא מהיום —
תאריך שנספר מהיום הוא התחייבות מומצאת. התיקון: מבט-קדימה שלילי על «אחרי» / «לאחר» צמוד למשך (בלי פסיק).
היום בהקשר הבדיקות: 8.11.2026.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", [
    "אשלם בשבוע אחרי החג",
    "אשלם בשבוע אחרי המשכורת",
    "אשלם ביומיים אחרי המשכורת",
    "אשלם בשלושה ימים אחרי שאקבל משכורת",
    "אשלם בשבוע לאחר החג",
    "אשלם בשבועיים אחרי החגים",
    "אשלם את הכל ב-3 ימים אחרי החג",
    "נעביר את היתרה בשבוע אחרי המשכורת",
])
def test_duration_after_event_has_no_invented_date(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE, (d.intent, d.tags)
    assert d.promise_date is None, (d.promise_date, d.tags)
    assert "vague_date" in d.tags, d.tags


@pytest.mark.parametrize("text,expected", [
    ("אשלם בשבוע", "2026-11-15"),
    ("אשלם ביומיים", "2026-11-10"),
    ("אשלם בשלושה ימים", "2026-11-11"),
    ("אשלם בשבועיים", "2026-11-22"),
    ("אשלם בשבוע הבא", "2026-11-19"),
    # פסיק לפני «אחרי» = משפט נפרד; המשך עדיין נספר מהיום
    ("אשלם בשבוע, אחרי זה נדבר", "2026-11-15"),
    # מילה שרק מתחילה ב«אחרי» אינה «אחרי»
    ("אשלם בשבוע אחריות שלי", "2026-11-15"),
])
def test_1019_dates_unchanged(text, expected):
    assert str(_d(text).promise_date) == expected


def test_after_holiday_alone_still_vague():
    d = _d("אשלם אחרי החג")
    assert d.promise_date is None and "vague_date" in d.tags
