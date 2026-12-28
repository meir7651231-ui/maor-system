"""מבקר 884 · vvvvvvvvvvvvvvvvvvvvvvv 🟡: «can I see the invoice» / «show me the invoice» ⇒ UNKNOWN ❓.

«send me the invoice» / «can I get a copy of the invoice» / «please send the invoice again» ⇒ COPY_REQUEST (תקין).
אבל בקשה לראות את החשבונית: «where can I see the invoice» / «can I see the invoice» / «show me the invoice» /
«I want to see the invoice» ⇒ UNKNOWN — הלקוח שמבקש לראות על מה הוא משלם לא מקבל העתק / פירוט.
בקרות: «send me the invoice» ⇒ COPY_REQUEST; «can I get a copy of the invoice» ⇒ COPY_REQUEST.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

CASES = ["where can I see the invoice", "can I see the invoice", "show me the invoice", "I want to see the invoice"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="vvvvvvvvvvvvvvvvvvvvvvv: «can I see the invoice» ⇒ UNKNOWN")
@pytest.mark.parametrize("text", CASES)
def test_en_see_invoice(text):
    d = _d(text)
    assert d.intent == Intent.COPY_REQUEST, (d.intent, d.tags)


@pytest.mark.parametrize("text", ["send me the invoice", "can I get a copy of the invoice"])
def test_control(text):
    assert _d(text).intent == Intent.COPY_REQUEST
