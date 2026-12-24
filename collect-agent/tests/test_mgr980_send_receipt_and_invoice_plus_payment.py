"""מנהל 980 · מבקר 799 🟠 — (א) «I'll send you the receipt / the bank statement on Friday» היו PROMISE 13.11 +
השהיית תזכורות, אף שמדובר במסמך ולא בתשלום; (ב) רגרסיה מ-978: «I'll send the invoice and the payment on Friday»
הפך ל-COPY_REQUEST וההבטחה אבדה. הכלל: מסמך לבדו ⇒ לא הבטחה; מסמך **ועוד** כסף ⇒ הבטחה עם מועד.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", [
    "I'll send you the receipt on Friday",
    "I'll send the receipts on Friday",
    "I'll send you the bank statement on Friday",
    "I'll send you my payslip on Friday",
    "I'll send you proof of payment on Friday",
    "We'll send you the receipt on Friday",
    "my accountant will send the receipt tomorrow",
    "I'll send the invoice and the documents on Friday",
])
def test_document_alone_is_not_a_promise(text):
    d = _d(text)
    assert d.intent is not Intent.PROMISE and d.promise_date is None, (d.intent, d.promise_date)


@pytest.mark.parametrize("text", [
    "I'll send the invoice and the payment on Friday",
    "I'll send the receipt and the money on Friday",
    "We'll send the invoice with the payment on Friday",
    "I'll send the documents plus the full amount on Friday",
    "I'll send the invoice and the rest on Friday",
])
def test_document_plus_money_stays_a_promise(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and str(d.promise_date) == "2026-11-13", (d.intent, d.promise_date)


@pytest.mark.parametrize("text", [
    "I'll send the payment and the invoice on Friday",
    "I'll send the money on Friday",
    "I'll send the bank transfer on Friday",
    "I'll send a check on Friday",
    "I'll send the invoice payment on Friday",
    "I'll send you the rest on Friday",
])
def test_money_object_unchanged(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and str(d.promise_date) == "2026-11-13", (d.intent, d.promise_date)


# שארית 980: «payment confirmation» — אישור תשלום הוא מסמך, אבל תבנית אחרת («payment … on Friday») עדיין תופסת.
@pytest.mark.xfail(strict=True, reason="שארית 980: «I'll send the payment confirmation on Friday» ⇒ PROMISE")
def test_residual_payment_confirmation():
    assert _d("I'll send the payment confirmation on Friday").intent is not Intent.PROMISE
