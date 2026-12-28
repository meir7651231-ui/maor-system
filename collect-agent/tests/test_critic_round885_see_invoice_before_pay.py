"""מבקר 885 · wwwwwwwwwwwwwwwwwwwwwww 🟠: «I want to see the invoice before I pay tomorrow» ⇒ UNKNOWN ❓.

תיקון 884 (c8cc203a): «I want to see the invoice» / «show me the invoice» ⇒ COPY_REQUEST (תקין); «show me the invoice,
I will pay tomorrow» ⇒ PROMISE (תקין); בעברית «אני רוצה לראות את החשבונית לפני שאשלם מחר» ⇒ PROMISE (תקין). אבל עם
«before I pay» באנגלית: «I want to see the invoice before I pay tomorrow» / «I want to check the invoice before I pay» /
«let me see the invoice before paying» / «I need to see the invoice before I pay it» ⇒ UNKNOWN — לא העתק, לא הבטחה.
בקרות: «send me the invoice before I pay tomorrow» ⇒ COPY_REQUEST;
«אני רוצה לראות את החשבונית לפני שאשלם מחר» ⇒ PROMISE.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

CASES = ["I want to see the invoice before I pay tomorrow", "I want to check the invoice before I pay",
         "let me see the invoice before paying", "I need to see the invoice before I pay it"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="wwwwwwwwwwwwwwwwwwwwwww: «see the invoice before I pay» ⇒ UNKNOWN")
@pytest.mark.parametrize("text", CASES)
def test_see_invoice_before_pay(text):
    d = _d(text)
    assert d.intent in (Intent.COPY_REQUEST, Intent.PROMISE), (d.intent, d.tags)


@pytest.mark.parametrize("text,intent", [("send me the invoice before I pay tomorrow", Intent.COPY_REQUEST),
                                         ("אני רוצה לראות את החשבונית לפני שאשלם מחר", Intent.PROMISE)])
def test_control(text, intent):
    assert _d(text).intent == intent
