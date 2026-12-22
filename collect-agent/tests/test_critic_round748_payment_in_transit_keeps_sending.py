"""מבקר 748 · OOOOOOOOOOOOOOOOOOO 🟠: «הכסף בדרך» / «the check is in the mail» ⇒ UNKNOWN בלי השהיה — התזכורות ממשיכות.

תשלום-בדרך הוא טענת-תשלום לכל דבר (כמו «שלחתי צ'ק בדואר» / «I mailed a check» ⇒ PAID_CLAIM + השהיה ל-15.11),
אבל בניסוח «בדרך» המנוע לא מזהה: «הכסף בדרך», «ההעברה בדרך», «הצ'ק בדרך», «the money is on its way»,
«the payment is on its way», «the check is in the mail» ⇒ UNKNOWN + Stop.NONE ⇒ התזכורת הבאה יוצאת כרגיל ללקוח/ה
שהודיע/ה שהתשלום כבר נשלח. כך גם צ'ק דחוי באנגלית: «I gave a postdated check», «I wrote you a check dated December 1»
⇒ UNKNOWN בלי השהיה, מול העברית «נתתי צ'ק דחוי ל-1.12» ⇒ `postdated_check` + השהיה ל-2.12.
מקצה לקצה: «הכסף בדרך» ⇒ paused_reason=None.
בקרות: «שלחתי צ'ק בדואר», «I mailed a check», «I sent you a check» ⇒ PAID_CLAIM+PAUSE;
«נתתי צ'ק דחוי ל-1.12» ⇒ postdated_check.
"""
import pytest

from app.conversation import Stop, respond
from evals.harness import build_ctx

IN_TRANSIT = ["הכסף בדרך", "ההעברה בדרך", "הצ'ק בדרך", "the money is on its way", "the payment is on its way",
              "the check is in the mail", "I gave a postdated check", "I wrote you a check dated December 1"]
CONTROLS = ["שלחתי צ'ק בדואר", "I mailed a check", "I sent you a check", "נתתי צ'ק דחוי ל-1.12"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="OOOOOOOOOOOOOOOOOOO: «הכסף בדרך» ⇒ UNKNOWN + Stop.NONE")
@pytest.mark.parametrize("text", IN_TRANSIT)
def test_payment_in_transit_pauses(text):
    d = _d(text)
    assert d.stop is not Stop.NONE, (d.intent, d.tags)


@pytest.mark.parametrize("text", CONTROLS)
def test_control_sent_check_pauses(text):
    assert _d(text).stop is not Stop.NONE


@pytest.mark.xfail(strict=True, reason="OOOOOOOOOOOOOOOOOOO: מקצה לקצה «הכסף בדרך» ⇒ paused_reason=None")
def test_e2e_money_on_its_way_pauses(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "הכסף בדרך")
    assert dict(svc.db.one("SELECT paused_reason FROM customers WHERE id=1"))["paused_reason"]


def test_e2e_control_mailed_check_pauses(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "שלחתי צ'ק בדואר")
    assert dict(svc.db.one("SELECT paused_reason FROM customers WHERE id=1"))["paused_reason"]
