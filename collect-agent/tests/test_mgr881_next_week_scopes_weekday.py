"""מנהל 881 (מבקר 662 GGGGGGGGGGGGGGGG 🟠): «שבוע הבא» שאינו צמוד לשם היום עדיין חל עליו.
היום ראשון 8.11.2026. לפני התיקון: «אשלם ביום שלישי, לא השבוע אלא בשבוע הבא» ⇒ 10.11 (השבוע).
הבקרות נועלות את מה שבמכוון לא השתנה: שלילה, «השבוע» בחיוב, חלופה / נסיגה / פיצול.
"""
from datetime import date

import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"})).promise_date


@pytest.mark.parametrize("text,expected", [
    ("אשלם בשבוע הבא אחרי יום שלישי", date(2026, 11, 17)),
    ("אשלם ביום שלישי, לא השבוע אלא בשבוע הבא", date(2026, 11, 17)),
    ("אשלם ביום שלישי, אבל של שבוע הבא", date(2026, 11, 17)),
    ("בשבוע הבא אני אשלם, אולי ביום רביעי", date(2026, 11, 18)),
    ("אשלם בשבוע הבא איפשהו ביום שלישי", date(2026, 11, 17)),
    ("בשבוע הבא, כנראה ביום חמישי, אעביר", date(2026, 11, 19)),
    ("שבוע הבא אשלם, נראה לי ברביעי", date(2026, 11, 18)),
    ("I'll pay on tuesday, not this week but next week", date(2026, 11, 17)),
    ("I'll pay next week sometime on tuesday", date(2026, 11, 17)),
    ("next week I will pay, probably thursday", date(2026, 11, 19)),
])
def test_next_week_applies_to_distant_weekday(text, expected):
    assert _d(text) == expected


@pytest.mark.parametrize("text,expected", [
    ("אשלם ביום שלישי", date(2026, 11, 10)),
    ("אשלם השבוע, ביום שלישי, לא בשבוע הבא", date(2026, 11, 10)),      # «השבוע» בחיוב, «שבוע הבא» נשלל
    ("אשלם ביום שלישי ולא בשבוע הבא", date(2026, 11, 10)),
    ("אשלם ביום שלישי הקרוב, לא בשבוע הבא", date(2026, 11, 10)),
    ("אשלם ביום שלישי או בשבוע הבא", date(2026, 11, 10)),               # חלופה — המועד המוקדם נשאר
    ("אשלם ביום שלישי, מקסימום בשבוע הבא", date(2026, 11, 10)),         # נסיגה
    ("אשלם ביום שלישי. אם לא, אז בשבוע הבא", date(2026, 11, 10)),
    ("אשלם חצי ביום שלישי וחצי בשבוע הבא", date(2026, 11, 10)),         # פיצול — התשלום הראשון
    ("אשלם ביום שלישי, בשבוע הבא אני בחו\"ל", date(2026, 11, 10)),      # «שבוע הבא» לא על התשלום
    ("אשלם בשבוע הבא ביום שלישי", date(2026, 11, 17)),                  # 879 — ללא שינוי
    ("אשלם ביום שישי של השבוע הבא", date(2026, 11, 20)),
    ("I'll pay on tuesday", date(2026, 11, 10)),
    ("I'll pay this week on tuesday, not next week", date(2026, 11, 10)),
    ("I'll pay on tuesday or next week", date(2026, 11, 10)),
    ("I'll pay half on tuesday and half next week", date(2026, 11, 10)),
])
def test_unchanged_controls(text, expected):
    assert _d(text) == expected


def test_end_to_end_draft_names_next_week_date(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "אשלם ביום שלישי, לא השבוע אלא בשבוע הבא")
    body = svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]
    assert "17.11" in body and "10.11" not in body


def test_next_week_about_something_else_before_the_promise():
    assert _d("אני בחו\"ל בשבוע הבא, אשלם ביום שלישי") == date(2026, 11, 10)
