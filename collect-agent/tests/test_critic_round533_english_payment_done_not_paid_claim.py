"""מבקר סבב 533 (🟡, גבי מנוע): «Payment completed / Payment done / Payment made / payment sent / I sent a check»
לא מזוהים כטענת תשלום.

[מאומת] הסט האנגלי (792) מזמין תשובה («Questions? Reply.»). טענת תשלום באנגלית בניסוח פעיל מזוהה («I paid», «I made
the payment», «Payment has been sent», «Transfer done», «Done, paid»), וגם המקבילות העבריות («התשלום נשלח», «העברה
בוצעה»). אבל הצורה הנפוצה ביותר בתשובת SMS קצרה — שם-עצם + פועל-עבר בלי נושא — ⇒ `detect` = [UNKNOWN]:
«Payment completed», «Payment done», «Payment made», «payment sent», «check sent», «I sent a check».
UNKNOWN ⇒ אין `paid_claim` ⇒ הלקוח לא מושהה והתזכורות ממשיכות לרדוף מי שכתב שהוא שילם (בניגוד ל«Transfer done»
באותו מבנה בדיוק, שכן מזוהה). נבדק גם מקצה לקצה ב-SMS: `paused_reason` נשאר ריק.
מצופה: «payment (sent|done|made|completed)» / «check sent» / «sent (a|the) check» ⇒ PAID_CLAIM, כמו «Transfer done».
✓ נבדק בלי ממצא: «I paid / already / yesterday / by bank transfer», «It was paid», «Paid in full», «paid.»; מחלוקת
  («I do not owe you anything», «This is not my invoice»), פריסה («can I split the payment»), הבטחה («I will pay on
  Sunday»), מספר שגוי, קטין — מזוהים. ℹ️ «Already settled» / «זה סודר» — UNKNOWN בשתי השפות (דו-משמעי: סודר = שולם
  או הוסדר הסדר) — עקבי, לא נרשם.
רכיב: app/conversation.py → PATTERNS[Intent.PAID_CLAIM] (אין צורת «payment/check + פועל-עבר» בלי נושא).
"""
from __future__ import annotations

import pytest

from app.conversation import Intent, detect

XF = pytest.mark.xfail(strict=True, reason="533: «Payment completed/done/made/sent» לא מזוהה כטענת תשלום")


@pytest.mark.parametrize("text", ["Transfer done", "Payment has been sent", "I made the payment", "Done, paid"])
def test_control_paid_claims(text):
    assert Intent.PAID_CLAIM in detect(text)


@XF
@pytest.mark.parametrize("text", ["Payment completed", "Payment done", "Payment made", "payment sent", "check sent",
                                  "I sent a check"])
def test_noun_past_tense_payment_is_paid_claim(text):
    assert Intent.PAID_CLAIM in detect(text)


@XF
def test_inbound_payment_completed_pauses(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "Payment completed")
    assert (svc.db.one("SELECT paused_reason FROM customers WHERE phone='050-1234567'")["paused_reason"] or "") != ""


def test_control_inbound_i_paid_pauses(svc):
    """שומר: «I paid» ב-SMS ⇒ השהיה paid_claim (הבסיס שה-xfail מעליו משווה אליו)."""
    svc.sync()
    svc.inbound("sms", "050-1234567", "I paid")
    assert svc.db.one("SELECT paused_reason FROM customers WHERE phone='050-1234567'")["paused_reason"] == "paid_claim"
