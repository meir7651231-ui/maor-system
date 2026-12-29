"""מבקר 900 · mmmmmmmmmmmmmmmmmmmmmmmm 🟠: «I can't pay until you send me the invoice» ⇒ CANT_PAY + טיוטת פריסה.

«לא אוכל לשלם עד שתשלחו חשבונית» ⇒ COPY_REQUEST (תקין); «I won't pay until you send the invoice» ⇒ conditional
(תקין); «I cannot pay until you send me the link» ⇒ HOW_TO_PAY (תקין). אבל «can't / לא יכול» עם חשבונית או שיחה:
«I can't pay until you send me the invoice» / «I can't pay until you call me» / «I can't pay without an invoice» /
«לא יכול לשלם עד שאקבל חשבונית» ⇒ CANT_PAY «סיפר/ה על קושי» + 3×400 ₪ — לקוח שמחכה לחשבונית/שיחה מקבל הצעת
פריסה, וחשבונית/שיחה לא נשלחות.
בקרות: «לא אוכל לשלם עד שתשלחו חשבונית» / «I won't pay until you send the invoice» ⇒ לא CANT_PAY.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

CASES = ["I can't pay until you send me the invoice", "I can't pay until you call me", "I can't pay without an invoice",
         "לא יכול לשלם עד שאקבל חשבונית"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="mmmmmmmmmmmmmmmmmmmmmmmm: cant pay until invoice ⇒ CANT_PAY")
@pytest.mark.parametrize("text", CASES)
def test_cant_until_invoice(text):
    d = _d(text)
    assert d.intent != Intent.CANT_PAY, (d.intent, d.tags)


@pytest.mark.parametrize("text", ["לא אוכל לשלם עד שתשלחו חשבונית", "I won't pay until you send the invoice"])
def test_control(text):
    assert _d(text).intent != Intent.CANT_PAY
