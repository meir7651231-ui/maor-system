"""מבקר סבב 546ב (🔴, גבי מנוע, תוקף 811 / TTTTTTTTTTT): עוד צורות היסט מעוגן באנגלית ⇒ העוגן לבדו, בביטחון.
(היום ראשון 13.12.2026):
«a year from today» ⇒ 13.12.2026 = היום (מצופה 13.12.2027) · «a fortnight from Friday» ⇒ 18.12 (מצופה 1.1.2027) ·
«two days before the 20th» ⇒ 20.12 (מצופה 18.12) · «the day after Friday» ⇒ 18.12 (מצופה 19.12) ·
«the day after the 15th» ⇒ 15.12 (מצופה 16.12) · «a week and a half from today» ⇒ היום (מצופה ~23.12 או מעורפל) ·
«a week or two from today» ⇒ היום (מצופה מעורפל / 20.12–27.12).
✓ נבדק בלי ממצא (811): «a week after Friday» ⇒ 25.12, «a month from the 15th» ⇒ 15.1, «3 weeks from Friday» ⇒ 8.1,
«a week from Friday the 25th» ⇒ 1.1, «a month after tomorrow» ⇒ 14.1; עברית «שבוע מיום שישי», «שבוע אחרי ה-15»,
«חודש מהיום», «יום אחרי שישי» ⇒ תקינים; «a week from next Monday» ⇒ מעורפל. ℹ️ «אשלם לפני שבוע מיום שישי» ⇒ 25.12
(«לפני» נבלע; פרשנות לא חד-משמעית — לא נרשם).
מקצה לקצה במייל (שעון ה-fixture: שני 9.11.2026): «I'll pay a year from today» ⇒ promise:until=2026-11-09 (היום) —
ההבטחה פגה מיד והתזכורות חוזרות מחר.
מצופה: year / fortnight / «N before» / «the day after» / «a week and a half» ⇒ עוגן±היסט, או מעורפל — לא העוגן.
רכיב: app/conversation.py → `_extract_date_en` (הרחבת 810/811).
"""
from __future__ import annotations

import re
from datetime import date

import pytest

from app.conversation import extract_date

TODAY = date(2026, 12, 13)


@pytest.mark.parametrize("text,want", [
    ("i'll pay a week after friday", date(2026, 12, 25)),
    ("i'll pay 3 weeks from friday", date(2027, 1, 8)),
    ("i'll pay a month from the 15th", date(2027, 1, 15)),
])
def test_control_811_fixed(text, want):
    assert extract_date(text, TODAY) == (want, False)


@pytest.mark.xfail(strict=True, reason="VVVVVVVVVVV: year/fortnight/before/day-after offsets ⇒ anchor (546b)")
@pytest.mark.parametrize("text,ok", [
    ("i'll pay a year from today", {date(2027, 12, 13)}),
    ("i'll pay a fortnight from friday", {date(2027, 1, 1)}),
    ("i'll pay two days before the 20th", {date(2026, 12, 18)}),
    ("i'll pay the day after friday", {date(2026, 12, 19)}),
    ("i'll pay the day after the 15th", {date(2026, 12, 16)}),
    ("i'll pay a week and a half from today", {date(2026, 12, 23), date(2026, 12, 24)}),
    ("i'll pay a week or two from today", {date(2026, 12, 20), date(2026, 12, 27)}),
])
def test_offset_not_anchor(text, ok):
    d, vague = extract_date(text, TODAY)
    assert d in ok or (d is None and vague), (text, d, vague)


def _until(svc, text):
    svc.sync()
    svc.email_webhook("c1@example.com", text, "mid-546b", subject="Re: reminder")
    r = svc.db.one("SELECT paused_reason FROM customers WHERE external_id='cl1'")["paused_reason"] or ""
    m = re.search(r"until=(\d{4}-\d{2}-\d{2})", r)
    return date.fromisoformat(m.group(1)) if m else None


def test_control_e2e_week_after_friday(svc):
    u = _until(svc, "I'll pay a week after Friday")
    assert u is not None and u >= date(2026, 11, 20), u


@pytest.mark.xfail(strict=True, reason="VVVVVVVVVVV: E2E «a year from today» ⇒ promise until today (546b)")
def test_e2e_year_from_today_not_today(svc):
    assert _until(svc, "I'll pay a year from today") != date(2026, 11, 9)
