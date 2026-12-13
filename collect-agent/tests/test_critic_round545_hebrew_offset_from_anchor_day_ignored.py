"""מבקר סבב 545 (🔴, גבי מנוע): היסט מעוגן בעברית נבלע ⇒ תאריך העוגן, בביטחון — המקבילה העברית של QQQQQQQQQQQ.

[מאומת] `app/conversation.py` → `extract_date` / `_extract_date_core` (כללי היום-בשבוע / «מחר» / «בעוד N»): הכלל של
היום-בשבוע או של «מחר» רץ על כל המחרוזת בלי לבדוק «שבוע/שבועיים מ-/אחרי» לפניו, ו«שאחרי הבא» לא נקרא כלל.
(היום ראשון 13.12.2026):
«אשלם שבוע מיום שישי» / «אשלם שבוע אחרי יום שישי» ⇒ 18.12 (שישי הקרוב; מצופה 25.12) ·
«אשלם שבוע אחרי מחר» ⇒ 14.12 (מחר; מצופה 21.12) · «אשלם בשני שאחרי הבא» ⇒ 14.12 (שני הקרוב; מצופה 21.12) ·
«אשלם שבועיים מיום ראשון» ⇒ 20.12 (ראשון הבא, בלי השבועיים) · «אשלם בעוד שבוע ממחר» ⇒ 20.12 (מצופה 21.12) —
כולם vague=False.
מקצה לקצה ב-SMS (שעון ה-fixture: שני 9.11.2026): «אשלם שבוע מיום שישי» ⇒ paused_reason='promise:until=2026-11-14'
⇒ התזכורות חוזרות שבוע לפני המועד שהלקוח נתן. «אשלם בעוד שבועיים» ⇒ until=2026-11-23 (תקין).
מצופה: עוגן + היסט (או מעורפל ⇒ «עד איזה תאריך?») — לא העוגן לבדו.
ℹ️ «אשלם שבוע מהיום» / «שבועיים מהיום» / «שבוע ממחר» / «שבוע מעכשיו» / «שבוע אחרי ה-15» / «בשבוע שאחרי הבא» ⇒ None
(לא טעות בטוחה — לא נרשם).
רכיב: app/conversation.py → `extract_date` (כללי יום-בשבוע / מחר / «בעוד N») .
"""
from __future__ import annotations

import re
from datetime import date

import pytest

from app.conversation import extract_date

TODAY = date(2026, 12, 13)   # ראשון


@pytest.mark.parametrize("text,want", [
    ("אשלם בעוד שבוע", date(2026, 12, 20)),
    ("אשלם בעוד שבועיים", date(2026, 12, 27)),
    ("אשלם מחר", date(2026, 12, 14)),
    ("אשלם ביום שישי", date(2026, 12, 18)),
])
def test_control_plain(text, want):
    assert extract_date(text, TODAY) == (want, False)


@pytest.mark.xfail(strict=True, reason="SSSSSSSSSSS: Hebrew offset from anchor ignored ⇒ anchor date (545)")
@pytest.mark.parametrize("text,ok", [
    ("אשלם שבוע מיום שישי", {date(2026, 12, 25)}),
    ("אשלם שבוע אחרי יום שישי", {date(2026, 12, 25)}),
    ("אשלם שבוע אחרי מחר", {date(2026, 12, 21)}),
    ("אשלם בשני שאחרי הבא", {date(2026, 12, 21)}),
    ("אשלם שבועיים מיום ראשון", {date(2026, 12, 27), date(2027, 1, 3)}),
    ("אשלם בעוד שבוע ממחר", {date(2026, 12, 21)}),
])
def test_hebrew_offset_from_anchor(text, ok):
    d, vague = extract_date(text, TODAY)
    assert d in ok or (d is None and vague), (text, d, vague)


def _until(svc, text):
    svc.sync()
    svc.inbound("sms", "050-1234567", text)
    r = svc.db.one("SELECT paused_reason FROM customers WHERE phone='050-1234567'")["paused_reason"] or ""
    m = re.search(r"until=(\d{4}-\d{2}-\d{2})", r)
    return date.fromisoformat(m.group(1)) if m else None


def test_control_e2e_in_two_weeks(svc):
    assert _until(svc, "אשלם בעוד שבועיים") == date(2026, 11, 23)


@pytest.mark.xfail(strict=True, reason="SSSSSSSSSSS: E2E promise until the anchor Friday (545)")
def test_e2e_week_from_friday_not_this_friday(svc):
    u = _until(svc, "אשלם שבוע מיום שישי")
    assert u is None or u >= date(2026, 11, 20), u
