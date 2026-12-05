"""מנהל 480 (גבי מנוע, מבקר 299🟡 A+B): קצוות לוח ב-_named_date / _month_day.

A · «29 בפברואר» בשנה לא-מעוברת קפץ ל-29.2 של השנה המעוברת הבאה (בעוד שנה) ⇒ עכשיו 28.2 של אותה שנה.
B · יום שלא קיים בשארית החודש («ב-30» ב-28.2) נצמד לסוף החודש = היום ⇒ אין דחייה ⇒ עכשיו החודש הבא.
"""
from __future__ import annotations

from datetime import date, timedelta

import pytest

from app.conversation import _month_day, _named_date


@pytest.mark.parametrize(("today", "want"), [
    (date(2027, 2, 10), date(2027, 2, 28)),   # שנה לא-מעוברת ⇒ 28.2 של השנה
    (date(2026, 12, 1), date(2027, 2, 28)),   # בדצמבר ⇒ 28.2 של השנה הבאה (לא None, לא 2028)
    (date(2028, 2, 10), date(2028, 2, 29)),   # שנה מעוברת ⇒ 29.2 כמקודם
])
def test_feb29(today, want):
    assert _named_date(today, 2, 29) == want


def test_feb30_31_still_invalid():
    assert _named_date(date(2027, 1, 5), 2, 30) is None
    assert _named_date(date(2027, 1, 5), 2, 31) is None
    assert _named_date(date(2027, 1, 5), 11, 31) is None


def test_month_day_never_today_and_never_past():
    """לכל יום בשנתיים ולכל יום 1–31: התוצאה עתידית, ותוך ≤ חודשיים; ואם היום קיים בחודש הנוכחי ועוד לא עבר — בו."""
    d = date(2027, 1, 1)
    while d < date(2029, 1, 1):
        for day in range(1, 32):
            r = _month_day(d, day)
            assert r > d, (d, day, r)
            assert (r - d).days <= 62, (d, day, r)
            assert r.day == day or r.day < day  # הצמדה לסוף חודש רק כלפי מטה
        d += timedelta(days=1)


@pytest.mark.parametrize(("today", "day", "want"), [
    (date(2027, 6, 5), 31, date(2027, 6, 30)),   # הצמדה עתידית נשמרת (בקרת 299)
    (date(2027, 4, 29), 31, date(2027, 4, 30)),  # מחר = סוף החודש — נשמר
    (date(2027, 2, 28), 30, date(2027, 3, 30)),
    (date(2027, 4, 30), 31, date(2027, 5, 31)),
    (date(2027, 1, 31), 30, date(2027, 2, 28)),  # עבר בחודש הנוכחי ⇒ החודש הבא, מוצמד
    (date(2027, 12, 31), 31, date(2028, 1, 31)),
])
def test_month_day_cases(today, day, want):
    assert _month_day(today, day) == want
