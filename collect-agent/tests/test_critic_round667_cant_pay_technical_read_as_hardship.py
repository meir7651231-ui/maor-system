"""מבקר 667 (LLLLLLLLLLLLLLLL 🟠): «לא יכול לשלם» + תקלה טכנית ⇒ «קושי» + הצעת פריסה.
מנהל 730 לימד ש«my card was declined» / «הקישור לא עובד» = ניסיון תשלום שנכשל (payment_failed — 💳 לבעל העסק).
אבל ברגע שהלקוח פותח ב«לא יכול לשלם»: «I can't pay, my card was declined», «I can't pay, the link doesn't work»,
«can't pay, link not working», «לא יכול לשלם, הקישור לא עובד» ⇒ CANT_PAY, «תודה ששיתפתם, אנחנו מבינים. אפשר לפרוס…»,
ולבעל העסק «סיפר/ה על קושי» — הלקוח רוצה לשלם עכשיו, התשלום נתקע. «I can't pay because the link is broken» ⇒
DISPUTE («🔴 חולק/ת על החוב»).
בקרות: «my card was declined» / «הקישור לא עובד» ⇒ payment_failed; «I can't pay right now» ⇒ פריסה.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="LLLLLLLLLLLLLLLL: «לא יכול לשלם» + תקלה ⇒ קושי/מחלוקת, לא payment_failed")
@pytest.mark.parametrize("text", ["I can't pay, my card was declined", "I can't pay, the link doesn't work",
                                  "can't pay, link not working", "לא יכול לשלם, הקישור לא עובד",
                                  "I can't pay because the link is broken"])
def test_cant_pay_technical_is_payment_failure(text):
    d = _d(text)
    assert "payment_failed" in d.tags and "לפרוס" not in (d.reply or ""), (d.intent, d.tags)


@pytest.mark.parametrize("text", ["my card was declined", "הקישור לא עובד"])
def test_control_payment_failed(text):
    assert "payment_failed" in _d(text).tags


def test_control_real_hardship():
    d = _d("I can't pay right now")
    assert d.intent.value == "cant_pay" and "לפרוס" in (d.reply or "")


@pytest.mark.xfail(strict=True, reason="LLLLLLLLLLLLLLLL: טיוטת פריסה ללקוח שהכרטיס שלו נדחה")
def test_end_to_end_card_declined_gets_plan(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "I can't pay, my card was declined")
    body = svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]
    assert "לפרוס" not in body


def test_control_end_to_end_card_declined(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "my card was declined")
    row = svc.db.one("SELECT body FROM drafts LIMIT 1")
    assert row is None or "לפרוס" not in row["body"]
