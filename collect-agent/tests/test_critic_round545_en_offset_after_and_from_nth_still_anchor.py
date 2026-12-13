"""מבקר סבב 545ב (🔴, גבי מנוע, תוקף 810 / QQQQQQQQQQQ): היסט מעוגן באנגלית — 810 תיקן רק
«N from today/tomorrow/<weekday>» ו-«<weekday> after next»;
צורות אחרות עדיין מחזירות את העוגן לבדו, בביטחון (vague=False). (היום ראשון 13.12.2026):
«a week from the 15th» ⇒ 15.12 (מצופה 22.12) · «10 days from the 15th» ⇒ 15.12 (מצופה 25.12) ·
«a week from Monday the 21st» ⇒ 21.12 (מצופה 28.12) · «a week after Friday» ⇒ 18.12 (מצופה 25.12) ·
«a week after the 20th» ⇒ 20.12 (מצופה 27.12) · «two days after tomorrow» ⇒ 14.12 (מצופה 16.12) ·
«a month from today» ⇒ 13.12 = היום (מצופה 13.1.2027).
מקצה לקצה במייל (שעון ה-fixture: שני 9.11.2026): «I'll pay a week after Friday» ⇒ promise:until לפני 20.11 —
התזכורות חוזרות שבוע לפני המועד שהלקוח נתן.
✓ נבדק בלי ממצא (810): «a week from today / tomorrow», «two weeks from Monday» ⇒ 28.12, «Monday after next» /
«the Friday after next» ⇒ השבוע הבא, «3 days from today»,
«a week from yesterday» / «I will not pay a week from today» ⇒ None.
מצופה: «N <units> from/after <anchor>» לכל עוגן (יום בחודש, יום-בשבוע + יום בחודש, «after»), «a month from» ⇒ חודש,
או מעורפל ⇒ שאלה — לא העוגן.
רכיב: app/conversation.py → `_extract_date_en` (הרחבת 810 לעוגן מעוגן).
"""
from __future__ import annotations

import re
from datetime import date

import pytest

from app.conversation import extract_date

TODAY = date(2026, 12, 13)


@pytest.mark.parametrize("text,want", [
    ("i'll pay a week from today", date(2026, 12, 20)),
    ("i'll pay two weeks from monday", date(2026, 12, 28)),
    ("i'll pay the friday after next", date(2026, 12, 25)),
])
def test_control_810_fixed(text, want):
    assert extract_date(text, TODAY) == (want, False)


@pytest.mark.xfail(strict=True, reason="TTTTTTTTTTT: anchored offset (after / from the Nth / a month) ⇒ anchor (545b)")
@pytest.mark.parametrize("text,want", [
    ("i'll pay a week from the 15th", date(2026, 12, 22)),
    ("i'll pay 10 days from the 15th", date(2026, 12, 25)),
    ("i'll pay a week from monday the 21st", date(2026, 12, 28)),
    ("i'll pay a week after friday", date(2026, 12, 25)),
    ("i'll pay a week after the 20th", date(2026, 12, 27)),
    ("i'll pay two days after tomorrow", date(2026, 12, 16)),
    ("i'll pay a month from today", date(2027, 1, 13)),
])
def test_offset_not_anchor(text, want):
    d, vague = extract_date(text, TODAY)
    assert d == want or (d is None and vague), (text, d, vague)


def _until(svc, text):
    svc.sync()
    svc.email_webhook("c1@example.com", text, "mid-545b", subject="Re: reminder")
    r = svc.db.one("SELECT paused_reason FROM customers WHERE external_id='cl1'")["paused_reason"] or ""
    m = re.search(r"until=(\d{4}-\d{2}-\d{2})", r)
    return date.fromisoformat(m.group(1)) if m else None


def test_control_e2e_week_from_today(svc):
    assert _until(svc, "I'll pay a week from today") == date(2026, 11, 16)


@pytest.mark.xfail(strict=True, reason="TTTTTTTTTTT: E2E «a week after Friday» ⇒ this Friday (545b)")
def test_e2e_week_after_friday(svc):
    u = _until(svc, "I'll pay a week after Friday")
    assert u is None or u >= date(2026, 11, 20), u
