"""מבקר סבב 433 · בסיס `29d524cc`.

✓ אימות: OOOOOOO ✓ (מנהל 664/666) · PPPPPPP ✓ (מנהל 665) · QQQQQQQ ✓ (מנהל 663). RRRRRRR — עדיין פתוח.
✓ תקיפת 665: «אני לא חייבת אותה כרגע» / «הקוד 123456 לא נכון» ⇒ לא מחלוקת (התיקון עובד); «חשבונית 123456 לא
נכונה» / «…היום וגם לא מחר, זו טעות» / «…עדיין? לא קיבלתי שום שירות» ⇒ מחלוקת (בקרה).
✓ דומיין · מעבר לשעון קיץ (שעה שלא קיימת): חלון השליחה מתחיל ב-08:00/09:00 ⇒ השעה החסרה (02:00–03:00) לא בחלון;
חיסור datetime מודע באותו אזור (פער «נאיבי» של שעה ב-MIN_GAP / STALE_DRAFT_HOURS) — שעה אחת בשנה, ללא נזק — לא נפתח.

SSSSSSS 🟠 [בעלים: מנוע AI] · `app/conversation.py` → `RX[Intent.DISPUTE]` (החרגת העיתוי של מנהל 665): תואר-זמן
אחרי «לא חייבת אותה» מבטל את כל ההתאמה, גם כשבהמשך המשפט יש סיבה מפורשת: «אני לא חייבת אותה **עכשיו כי היא
שגויה**» / «…עכשיו, היא בכלל לא שלי» ⇒ `unknown` (לפני 665: dispute). התוצאה: `disputed=0`, ו-`plan()` בונה
תזכורת לחשבונית שהלקוחה הצהירה שהיא שגויה / לא שלה. הצעה: ההחרגה רק כשאין אחריה סיבת מחלוקת («כי», «שגוי»,
«לא שלי», «טעות»), או לזהות «היא שגויה» / «היא לא שלי» (כינוי = החשבונית) כמחלוקת בפני עצמה.
"""
from __future__ import annotations

from dataclasses import replace
from datetime import timedelta

import pytest

from app.conversation import detect

WITH_REASON = ["אני לא חייבת אותה עכשיו כי היא שגויה", "אני לא חייבת אותה עכשיו, היא בכלל לא שלי"]


@pytest.mark.parametrize("text", ["חשבונית 123456 לא נכונה", "אני לא חייבת אותה היום וגם לא מחר, זו טעות",
                                  "אני לא חייבת אותה עדיין? לא קיבלתי שום שירות"])
def test_dispute_still_detected_control(text):
    assert "dispute" in [i.value for i in detect(text)]


@pytest.mark.parametrize("text", ["אני לא חייבת אותה כרגע", "הקוד 123456 לא נכון"])
def test_timing_and_code_not_dispute_control(text):
    assert "dispute" not in [i.value for i in detect(text)]


@pytest.mark.parametrize("text", WITH_REASON)
def test_timing_with_reason_is_dispute(text):
    assert "dispute" in [i.value for i in detect(text)]


def test_no_reminder_after_timing_with_reason(svc, clock):
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat())
    svc.sync()
    svc.inbound("sms", "050-1234567", WITH_REASON[0])
    clock.now += timedelta(days=3)
    svc.sync()
    rids = svc.plan()
    # גבי מנוע: plan() מחזיר מזהי תזכורות לכל הלקוחות (לקוח 2 בפיקסצ'ר לא כתב כלום ⇒ תזכורת לגיטימית).
    # הבדיקה הנכונה: אין תזכורת ללקוחה 1 שחלקה, והיא מסומנת disputed.
    sql = "SELECT i.customer_id FROM reminders r JOIN invoices i ON i.id=r.invoice_id WHERE r.id=?"
    mine = [r for r in rids if svc.db.one(sql, (r,))["customer_id"] == 1]
    assert not mine
    assert svc.db.one("SELECT disputed FROM customers WHERE id=1")["disputed"]


# גבי מנוע (תיקון SSSSSSS): סיבה מפורשת אחרי תואר-הזמן ⇒ מחלוקת; קושי / «כי» בלי סיבת-מחלוקת / «לא נכון לי» ⇒ לא.
@pytest.mark.parametrize("text", ["אני לא חייבת אותה עכשיו כי לא הזמנתי את זה",
                                  "אני לא חייבת אותה עכשיו כי יש טעות בסכום",
                                  "אני לא חייבת אותה כרגע, הסכום שגוי"])
def test_timing_with_more_reasons_is_dispute(text):
    assert "dispute" in [i.value for i in detect(text)]


@pytest.mark.parametrize("text", ["אני לא חייבת אותה עכשיו כי אין לי כסף",
                                  "אני לא חייבת אותה עכשיו, אין לי כסף לא קיבלתי משכורת",
                                  "אני לא חייבת אותה עכשיו, זה לא נכון לי", "אני לא חייבת אותה עדיין, אשלם מחר",
                                  "אני לא חייבת אותה היום, אבל מחר כן"])
def test_timing_without_dispute_reason_not_dispute(text):
    assert "dispute" not in [i.value for i in detect(text)]
