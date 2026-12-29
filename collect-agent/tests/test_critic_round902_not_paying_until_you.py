"""מבקר 902 · oooooooooooooooooooooooo 🟠: «not paying until you call me / send the invoice» ⇒ DISPUTE.

תיקון 901 (68987b46): «not paying till next week» / «not gonna pay until friday» ⇒ PROMISE (תקין); «I will not pay
until you call me» ⇒ conditional (תקין); «no payment until you send the invoice» ⇒ COPY_REQUEST (תקין). אבל אותו
ניסוח-יומיומי עם תנאי-לעסק: «not paying until you call me» / «not paying until you send the invoice» / «not gonna
pay until you call me» / «not paying till you send the link» ⇒ DISPUTE «🔴 חולק/ת על החוב» — לקוח שמבקש שיחה /
חשבונית / קישור מסומן כחולק, ושום דבר לא נשלח.
בקרות: «I will not pay until you call me» ⇒ conditional; «no payment until you send the invoice» ⇒ לא DISPUTE.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

CASES = ["not paying until you call me", "not paying until you send the invoice", "not gonna pay until you call me",
         "not paying till you send the link"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="oooooooooooooooooooooooo: «not paying until you call me» ⇒ DISPUTE")
@pytest.mark.parametrize("text", CASES)
def test_not_paying_until_you(text):
    d = _d(text)
    assert d.intent != Intent.DISPUTE, (d.intent, d.tags)


@pytest.mark.parametrize("text", ["I will not pay until you call me", "no payment until you send the invoice"])
def test_control(text):
    assert _d(text).intent != Intent.DISPUTE
