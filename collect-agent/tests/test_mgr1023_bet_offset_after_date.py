"""מנהל 1023 · מבקר 837 (AAAAAAAAAAAAAAAAAAAAAAA): «ב-» + משך + «(ש)אחרי <תאריך מעוגן>» ⇒ העוגן + המשך.

היה: «אשלם בשבוע אחרי יום שישי» ⇒ 13.11 (יום שישי עצמו, שבוע מוקדם מדי) · «אשלם ביומיים אחרי ה-10» ⇒ בלי תאריך ·
«אשלם בשבוע, אחרי החג» (פסיק) ⇒ 15.11 מומצא. היום בבדיקות: 8.11.2026 (יום ראשון).
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

FIXED = [
    ("אשלם בשבוע אחרי יום שישי", "2026-11-20"),
    ("אשלם ביום שאחרי יום שישי", "2026-11-14"),
    ("אשלם ביום אחרי יום שישי", "2026-11-14"),
    ("אשלם ביומיים אחרי ה-10", "2026-11-12"),
    ("אשלם ב-3 ימים אחרי ה-10", "2026-11-13"),
    ("אשלם בשלושה ימים אחרי יום שלישי", "2026-11-13"),
    ("נעביר את היתרה בשבוע לאחר יום שישי", "2026-11-20"),
    # זהה לצורה בלי «ב-» («שבועיים אחרי מחר» ⇒ 22.11 היום; 23.11 היה מדויק — שארית 1023 א). היה: 9.11.
    ("אשלם את הכל בשבועיים אחרי מחר", "2026-11-22"),
    ("אשלם בשבוע אחרי 10.11", "2026-11-17"),
]
VAGUE = [
    "אשלם בשבוע, אחרי החג",
    "אשלם ביומיים, אחרי המשכורת",
    "אשלם בשבוע , לאחר החגים",
    "אשלם בשבוע אחרי החג",
    "אשלם ביום שאחרי החג",
    "אשלם ביומיים אחרי המשכורת",
]
UNCHANGED = [
    ("אשלם בשבוע, אחרי זה נדבר", "2026-11-15"),
    ("אשלם בשבוע, אחרי כן נסגור את השאר", "2026-11-15"),
    ("אשלם בשבוע", "2026-11-15"),
    ("אשלם ביומיים", "2026-11-10"),
    ("אשלם שבוע אחרי יום שישי", "2026-11-20"),
    ("אשלם יום אחרי יום שישי", "2026-11-14"),
    ("אשלם ביום שישי", "2026-11-13"),
    ("אשלם אחרי יום שישי", "None"),
]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize(("text", "want"), FIXED)
def test_bet_duration_after_anchor_adds_offset(text, want):
    d = _d(text)
    assert str(d.promise_date) == want, (d.intent, d.promise_date)


@pytest.mark.parametrize("text", VAGUE)
def test_duration_after_event_gets_no_invented_date(text):
    d = _d(text)
    assert d.promise_date is None, (d.intent, d.promise_date)


@pytest.mark.parametrize(("text", "want"), UNCHANGED)
def test_unchanged(text, want):
    d = _d(text)
    assert str(d.promise_date) == want, (d.intent, d.promise_date)
