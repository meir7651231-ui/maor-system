"""משפט 8.12 §3א (מנהל 679): «אם אשלם, תפסיקו?» — «התזכורות נפסקות» מאושר רק לחשבונית יחידה בלי הסדר.

לפני: אותו נוסח לכולם. לקוח עם שתי חשבוניות שמשלם אחת ומקבל תזכורת על השנייה, או לקוח בהסדר שמשלם תשלום אחד —
הובטח לו «נפסקות» (הטעיה אפשרית, הגנת הצרכן §2). עכשיו נוסח לפי המצב, בשני מסלולי הטיוטה (הבטחה / לא-זוהה).
הסדר גובר על ריבוי חשבוניות (ההסדר עצמו מכסה אותן). תמיד באישור בעל העסק — לא נוגע ב-auto_send."""
from __future__ import annotations

from datetime import date

import pytest

from app.conversation import (
    STOP_AFTER_PAY_ANSWER,
    STOP_AFTER_PAY_MULTI,
    STOP_AFTER_PAY_PLAN,
    Context,
    OpenInvoice,
    respond,
)

ONE = (OpenInvoice("1042", 120000),)
TWO = (OpenInvoice("1042", 120000), OpenInvoice("1043", 50000))


def _ctx(**kw):
    base = dict(today=date(2026, 12, 7), business="סטודיו דנה", customer_name="יוסי כהן", invoices=ONE,
                payment_link="https://pay.example/abc123", channel="sms", footer_len=16)
    base.update(kw)
    return Context(**base)


CASES = [(dict(), STOP_AFTER_PAY_ANSWER), (dict(invoices=TWO), STOP_AFTER_PAY_MULTI),
         (dict(plan_approved=True), STOP_AFTER_PAY_PLAN), (dict(invoices=TWO, plan_approved=True), STOP_AFTER_PAY_PLAN)]
ALL = {STOP_AFTER_PAY_ANSWER, STOP_AFTER_PAY_MULTI, STOP_AFTER_PAY_PLAN}


@pytest.mark.parametrize("channel", ["sms", "email"])
@pytest.mark.parametrize("text", ["אם אשלם מחר, תפסיקו?", "כשאשלם, תפסיקו", "if i pay tomorrow will you stop?"])
@pytest.mark.parametrize("kw,want", CASES)
def test_wording_by_situation(kw, want, text, channel):
    d = respond(text, _ctx(channel=channel, **kw))
    assert d.reply and want in d.reply, d.reply
    assert [a for a in ALL if a in d.reply] == [want]
    assert "stop_after_pay_q" in d.tags
    assert d.auto_send is False
