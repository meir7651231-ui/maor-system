"""מבקר 799 · NNNNNNNNNNNNNNNNNNNNN 🟠: שארית fa89445a (מנהל 978) — מסמך-שאינו-תשלום עדיין ⇒ PROMISE + רגרסיה.

(א) «I'll send you the receipt on Friday» / «I'll send you the bank statement on Friday» ⇒ PROMISE 13.11 — מסמך, לא
תשלום; «the invoice» / «the contract» / «the documents» כבר לא הבטחה, ו-«אשלח לכם את הקבלה ביום שישי» ⇒ COPY_REQUEST.
(ב) רגרסיה מ-fa89445a: «I'll send the invoice and the payment on Friday» ⇒ COPY_REQUEST (לפני: PROMISE 13.11) — ההבטחה
אבדה; בסדר ההפוך «I'll send the payment and the invoice on Friday» ⇒ PROMISE 13.11 (תקין).
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="NNNNNNNNNNNNNNNNNNNNN: «I'll send you the receipt on Friday» ⇒ PROMISE")
@pytest.mark.parametrize("text", ["I'll send you the receipt on Friday", "I'll send you the bank statement on Friday"])
def test_send_document_not_promise(text):
    assert _d(text).intent is not Intent.PROMISE


@pytest.mark.xfail(strict=True, reason="NNNNNNNNNNNNNNNNNNNNN: «the invoice and the payment» ⇒ COPY_REQUEST (רגרסיה)")
@pytest.mark.parametrize("text", ["I'll send the invoice and the payment on Friday"])
def test_send_invoice_and_payment_is_promise(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and str(d.promise_date) == "2026-11-13", (d.intent, d.promise_date)


@pytest.mark.parametrize("text", ["I'll send the payment and the invoice on Friday", "I'll send the money on Friday",
                                  "I'll send you the rest on Friday"])
def test_control_send_payment_promise(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and str(d.promise_date) == "2026-11-13"


@pytest.mark.parametrize("text", ["I'll send you the invoice on Friday", "I'll send you the contract on Friday"])
def test_control_send_document_not_promise(text):
    assert _d(text).intent is not Intent.PROMISE
