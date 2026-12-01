"""מבקר סבב 352: תקיפת מנהל 549 (NNN) + תשובות לקוח במייל (ציטוט, חתימה, HTML, מחוץ-למשרד, Fwd, RE: RE:).

נבדק [מאומת]:
  ✓ 549 NNN: הבטחה (19.11) + «אשלם בקרוב»/«עוד לא בטוח מתי»/«כשאקבל משכורת» ⇒ נשמרת, «המועד שרשמנו… בתוקף»;
    הבטחה קצרה (מחר) + «אשלם בקרוב»/«אל דאגה» ⇒ לא מוארכת בשקט (שואלים «עד מתי?»); בלי הבטחה ⇒ «עד מתי?»;
    «אשלם בקרוב, אולי מחר» / «בעוד 3 ימים» ⇒ המועד החדש; «בעוד חודש»/«15 בדצמבר» ⇒ promise_over_limit לבעל העסק.
    ℹ️ «אשלם אחרי הפסח» בנובמבר ⇒ מעורפל (5½ חודשים) — עם הבטחה קיימת נשמרת, בלי ⇒ «עד מתי?».
  ✓ מייל: ציטוט Gmail «On … wrote: > … שילמתי … הסר» ⇒ לא נקרא (תודה / ignored); Outlook «From: … Sent:» ⇒ לא נקרא;
    HTML בלבד «<p>שילמתי&nbsp;אתמול</p>» ⇒ paid_claim; «RE: RE: RE: Re:» + «אשלם מחר» ⇒ הבטחה; חתימה ארוכה
    («אין לשלם לפני אישור הנהלה») / «נשלח מה-iPhone» ⇒ הבטחה; Fwd עם «שילמתי» ⇒ לבעל העסק (שמרני).
  🟡 OOO · app/conversation.py → _decide (מסנן `_AUTO_REPLY`, qa21): ההתעלמות ממענה אוטומטי חלה רק במצבים
    AWAITING_PLAN_REPLY/PROMISED/PLAN_PENDING_OWNER/AWAITING_DATE/AWAITING_OWNER — **לא ב-IDLE**, שהוא המסלול הנפוץ
    (תזכורת ⇒ «מחוץ למשרד»). «אני מחוץ למשרד עד 20.11…» / «I am out of the office until November 20…» (נושא «Automatic
    reply:» / «Out of Office:») ⇒ «❓ הודעה מ-דנה כהן שלא זיהיתי» + כרטיס needs_owner — רעש בכל תזכורת ללקוח בחופשה.
"""
from __future__ import annotations

from datetime import timedelta

import pytest

Q = ("\n\nOn Mon, Nov 9, 2026 at 10:00 סטודיו מאיר <x@studio.example> wrote:\n"
     "> שלום דנה, זו תזכורת. אם כבר שילמתם — אפשר להשיב «שילמתי».\n> להפסקה: השיבו «הסר»\n")


def _mail(svc, body, subject, tag):
    object.__setattr__(svc.s, "email_reply_to", "owner@studio.example")
    svc.sync()
    svc.plan()
    r = svc.email_webhook("c1@example.com", body, f"mid-{tag}", subject=subject)
    c = svc.db.one("SELECT opted_out, paused_reason FROM customers WHERE external_id='cl1'")
    d = svc.db.one("SELECT intent, status FROM drafts ORDER BY id DESC LIMIT 1")
    return r, dict(c), (dict(d) if d else None)


def test_549_vague_keeps_promise(svc, fake_gi, clock):
    svc.sync()
    svc.inbound("sms", "050-1234567", "אשלם בעוד 10 ימים")
    clock.now += timedelta(hours=1)
    svc.inbound("sms", "050-1234567", "אשלם בקרוב")
    assert svc.db.one("SELECT paused_reason FROM customers WHERE external_id='cl1'")["paused_reason"] \
        == "promise:until=2026-11-19"


def test_quoted_reminder_not_read(svc, fake_gi):
    r, c, _ = _mail(svc, "תודה, אבדוק" + Q, "Re: תזכורת", "q")
    assert r["intent"] == "thanks" and c == {"opted_out": 0, "paused_reason": None}


@pytest.mark.parametrize(("body", "subject", "intent"), [
    ("<html><body><p>שילמתי&nbsp;אתמול</p><br><p>בברכה</p></body></html>", "Re: תזכורת", "paid_claim"),
    ("אשלם מחר", "RE: RE: RE: Re: תזכורת", "promise"),
    ("אשלם מחר\n\n--\nדנה כהן | מנהלת כספים\nאין לשלם לפני אישור הנהלה\nהודעה זו חסויה", "Re: תזכורת", "promise"),
])
def test_email_forms_controls(svc, fake_gi, body, subject, intent):
    r, _, _ = _mail(svc, body, subject, intent)
    assert r["intent"] == intent



@pytest.mark.parametrize(("body", "subject"), [
    ("אני מחוץ למשרד עד 20.11 ואחזור לענות כשאשוב.", "Automatic reply: תזכורת"),
    ("I am out of the office until November 20 with limited access to email.", "Out of Office: Re: reminder"),
])
def test_out_of_office_in_idle_no_owner_card(svc, fake_gi, body, subject):
    _, c, d = _mail(svc, body, subject, "ooo")
    assert (d is None or d["status"] != "needs_owner") and c["paused_reason"] is None


def test_out_of_office_in_idle_with_payment_word_not_swallowed(svc, fake_gi):
    """מנהל 551 (בקרה ל-OOO): מסנן המענה האוטומטי ב-IDLE לא בולע הודעה אנושית עם מילת תשלום."""
    r, c, _ = _mail(svc, "אני בחופשה עד 20.11, אשלם כשאחזור", "Re: תזכורת", "ooo-pay")
    assert r["intent"] == "promise" and c["paused_reason"] is not None
