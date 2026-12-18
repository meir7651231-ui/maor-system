"""מנהל 879 (מבקר 661 FFFFFFFFFFFFFFFF 🟠): «בשבוע הבא ביום שלישי» נרשם ליום שלישי **השבוע**.

באג: «שבוע הבא» נבלע כשלצידו יום בשבוע ⇒ הבטחה ל-10.11 במקום 17.11, והתזכורת הבאה יצאה שבוע לפני המועד
שהלקוח נתן במפורש. עכשיו: «שבוע הבא» צמוד ליום ⇒ אותו יום בשבוע שמתחיל בראשון הבא (ראשון–שבת).
"""
from __future__ import annotations

from dataclasses import replace
from datetime import date

import pytest

from app.conversation import respond
from evals.harness import build_ctx

SUN = date(2026, 11, 8)


def _p(text, today=SUN):
    return respond(text, replace(build_ctx({"total": 120000, "name": "דנה כהן"}), today=today)).promise_date


@pytest.mark.parametrize("text,expected", [
    ("אשלם בשבוע הבא ביום שלישי", date(2026, 11, 17)), ("אשלם ביום שלישי בשבוע הבא", date(2026, 11, 17)),
    ("אשלם שבוע הבא ביום רביעי", date(2026, 11, 18)),
    ("אעביר בשבוע הבא בשני", date(2026, 11, 16)), ("אשלם ביום ראשון בשבוע הבא", date(2026, 11, 15)),
    ("אשלם בשישי של השבוע הבא", date(2026, 11, 20)),
    ("next week on tuesday I will pay", date(2026, 11, 17)), ("i'll pay tuesday next week", date(2026, 11, 17)),
    ("i will pay on friday of next week", date(2026, 11, 20)),
])
def test_next_week_plus_weekday_is_next_week(text, expected):
    assert _p(text) == expected


def test_on_saturday_next_week_starts_tomorrow():
    assert _p("אשלם בשבוע הבא ביום שלישי", date(2026, 11, 14)) == date(2026, 11, 17)


@pytest.mark.parametrize("text,expected", [
    ("אשלם ביום שלישי", date(2026, 11, 10)), ("אשלם בשבוע הבא", date(2026, 11, 15)),
    ("i'll pay on tuesday", date(2026, 11, 10)), ("i'll pay next week", date(2026, 11, 15)),
    ("אשלם בסוף השבוע הבא", date(2026, 11, 19)),
])
def test_unchanged(text, expected):
    assert _p(text) == expected
