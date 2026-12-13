"""מבקר סבב 544 (🔴, גבי מנוע): הבטחת תשלום באנגלית עם היסט מעוגן — «a week from today» / «two weeks from today» /
«ten days from today» / «a week from tomorrow» / «a week from Friday» / «Monday after next» — נרשמת לתאריך העוגן עצמו
(היום / מחר / שישי הקרוב / שני הקרוב), בביטחון (vague=False). ההיסט נבלע.

[מאומת] `app/conversation.py` → `_extract_date_en`: כלל «today/tonight» (וכלל tomorrow, וכלל היום-בשבוע) רץ על
המחרוזת כולה בלי לבדוק «N days/weeks from» לפניו; כלל «in N days/weeks» דורש «in/within» ולכן לא תופס «a week from».
«Monday after next» ⇒ כלל היום-בשבוע מחזיר את שני הקרוב.
מקצה לקצה (שעון ה-fixture: 9.11.2026): הלקוחה כותבת במייל «I'll pay a week from today» ⇒
paused_reason='promise:until=2026-11-09' — ההבטחה «פגה» באותו יום והתזכורות חוזרות מחר, שבוע לפני המועד שהלקוחה
נתנה (טעות בטוחה-בעצמה). «I'll pay in 7 days» ⇒ until=2026-11-16 (תקין).
מצופה: «N <units> from <anchor>» ⇒ עוגן + N; «<weekday> after next» ⇒ המופע השני; או לפחות מעורפל (שאלה) — לא העוגן.
ℹ️ «a week from now» / «3 days from now» ⇒ None (לא טעות בטוחה — לא נרשם).
רכיב: app/conversation.py → `_extract_date_en`.
"""
from __future__ import annotations

from datetime import date

import pytest

from app.conversation import extract_date

TODAY = date(2026, 12, 13)   # ראשון

CASES = [
    ("i'll pay a week from today", date(2026, 12, 20)),
    ("i'll pay two weeks from today", date(2026, 12, 27)),
    ("i'll pay ten days from today", date(2026, 12, 23)),
    ("i'll pay a week from tomorrow", date(2026, 12, 21)),
    ("i'll pay a week from friday", date(2026, 12, 25)),
    ("i'll pay monday after next", date(2026, 12, 21)),
]


@pytest.mark.parametrize("text,want", [
    ("i'll pay in a week", date(2026, 12, 20)),
    ("i'll pay in 10 days", date(2026, 12, 23)),
    ("i'll pay tomorrow", date(2026, 12, 14)),
    ("i'll pay this friday", date(2026, 12, 18)),
])
def test_control_plain_offsets(text, want):
    assert extract_date(text, TODAY) == (want, False)


@pytest.mark.xfail(strict=True, reason="QQQQQQQQQQQ: offset from anchor ignored ⇒ anchor date (544)")
@pytest.mark.parametrize("text,want", CASES)
def test_offset_from_anchor_not_anchor(text, want):
    d, vague = extract_date(text, TODAY)
    assert d == want or (d is None and vague), (text, d, vague)


def _promise(svc, text):
    svc.sync()
    svc.email_webhook("c1@example.com", text, "mid-544", subject="Re: reminder")
    return svc.db.one("SELECT paused_reason FROM customers WHERE external_id='cl1'")["paused_reason"] or ""


def test_control_e2e_in_7_days(svc):
    assert "until=2026-11-16" in _promise(svc, "I'll pay in 7 days")


@pytest.mark.xfail(strict=True, reason="QQQQQQQQQQQ: «a week from today» ⇒ promise until today (544)")
def test_e2e_week_from_today_not_until_today(svc):
    assert "until=2026-11-09" not in _promise(svc, "I'll pay a week from today")
