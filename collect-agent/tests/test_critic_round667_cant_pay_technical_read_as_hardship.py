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


# מנהל 886: הרחבות ובקרות לתיקון.
@pytest.mark.parametrize("text", ["I can't pay, the payment link is broken", "the payment link is broken",
                                  "the link doesn't work", "we cannot pay since our card keeps getting declined",
                                  "לא יכולה לשלם כי הכרטיס נדחה", "אני לא יכול לשלם, ביט לא עובד",
                                  "אנחנו לא מצליחים לשלם, אתר התשלום לא עובד"])
def test_886_more_bare_cant_pay_technical(text):
    d = _d(text)
    assert d.intent.value == "how_to_pay" and "payment_failed" in d.tags and not d.auto_send
    assert d.stop.value == "none" and "💳" in d.owner_summary and "לפרוס" not in (d.reply or "")


@pytest.mark.parametrize("text", ["I can't pay, I lost my job and my card was declined",
                                  "לא יכול לשלם, אין לי כסף והקישור לא עובד",
                                  "I can't pay right now, my card was declined"])
def test_886_control_real_hardship_beside_failure(text):
    d = _d(text)
    assert d.intent.value == "cant_pay" and "payment_failed" not in d.tags


@pytest.mark.parametrize("text", ["the link is broken, I'm not paying",
                                  "your link is broken and so is the oven you sold me",
                                  "I can't pay for this, the link is broken and the work was bad"])
def test_886_control_real_dispute_beside_failure(text):
    d = _d(text)
    assert d.intent.value == "dispute" and "payment_failed" not in d.tags
