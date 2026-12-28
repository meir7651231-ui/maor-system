"""מבקר 886 · yyyyyyyyyyyyyyyyyyyyyyy 🟠: «אני רוצה חשבונית» / «אני רוצה לראות את החשבונית» ⇒ UNKNOWN ❓.

תיקון 885 (7a61e5b4) באנגלית: «I want to see the invoice (before I pay)» / «I need to see the invoice before I pay it»
⇒ COPY_REQUEST (תקין); בעברית «תשלחו חשבונית» ⇒ COPY_REQUEST (תקין). אבל המקבילות העבריות עם «רוצה / צריך»:
«אני רוצה חשבונית» / «אני רוצה לראות את החשבונית» / «לפני שאני משלם אני רוצה חשבונית» / «אני צריך חשבונית לפני
שאני משלם» ⇒ UNKNOWN — הלקוח שמבקש חשבונית לא מקבל אותה.
בקרות: «תשלחו חשבונית» ⇒ COPY_REQUEST; «I want to see the invoice» ⇒ COPY_REQUEST.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

CASES = ["אני רוצה חשבונית", "אני רוצה לראות את החשבונית", "לפני שאני משלם אני רוצה חשבונית",
         "אני צריך חשבונית לפני שאני משלם"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="yyyyyyyyyyyyyyyyyyyyyyy: «אני רוצה חשבונית» ⇒ UNKNOWN")
@pytest.mark.parametrize("text", CASES)
def test_he_want_invoice(text):
    d = _d(text)
    assert d.intent == Intent.COPY_REQUEST, (d.intent, d.tags)


@pytest.mark.parametrize("text", ["תשלחו חשבונית", "I want to see the invoice"])
def test_control(text):
    assert _d(text).intent == Intent.COPY_REQUEST
