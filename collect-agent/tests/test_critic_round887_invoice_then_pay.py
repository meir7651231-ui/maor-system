"""מבקר 887 · zzzzzzzzzzzzzzzzzzzzzzz 🟡: «קודם תשלחו חשבונית ואז אשלם» ⇒ הבטחה בלי תאריך, בלי חשבונית.

«כשתשלחו חשבונית אשלם» ⇒ conditional_promise (תקין — התנאי מוצג); «ברגע שתשלחו חשבונית אני משלם» ⇒ COPY_REQUEST
(תקין). אבל: «קודם תשלחו חשבונית ואז אשלם» / «תשלחו לי פירוט ואז אשלם» / «send me the invoice and then I will pay» /
«אחרי שאקבל חשבונית אשלם» ⇒ PROMISE רגיל «אמר/ה שישלם (בלי תאריך). שאלתי עד מתי» — הבקשה לחשבונית נבלעת, הסוכן
שואל «עד מתי» במקום לשלוח את החשבונית שהלקוח מתנה בה את התשלום.
בקרות: «כשתשלחו חשבונית אשלם» ⇒ conditional_promise; «ברגע שתשלחו חשבונית אני משלם» ⇒ COPY_REQUEST.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

CASES = ["קודם תשלחו חשבונית ואז אשלם", "תשלחו לי פירוט ואז אשלם", "send me the invoice and then I will pay",
         "אחרי שאקבל חשבונית אשלם"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _ok(d):
    return d.intent == Intent.COPY_REQUEST or "conditional_promise" in d.tags


@pytest.mark.xfail(strict=True, reason="zzzzzzzzzzzzzzzzzzzzzzz: «קודם תשלחו חשבונית ואז אשלם» ⇒ PROMISE בלי חשבונית")
@pytest.mark.parametrize("text", CASES)
def test_invoice_then_pay(text):
    d = _d(text)
    assert _ok(d), (d.intent, d.tags)


@pytest.mark.parametrize("text", ["כשתשלחו חשבונית אשלם", "ברגע שתשלחו חשבונית אני משלם"])
def test_control(text):
    assert _ok(_d(text))
