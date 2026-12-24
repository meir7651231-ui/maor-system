"""מבקר 801 · PPPPPPPPPPPPPPPPPPPPP 🟠: שארית 6cb5744b (מנהל 980) — מסמך+כסף בעברית אבד + payment receipt.

(א) 980 תיקן באנגלית «I'll send the invoice and the payment on Friday» ⇒ PROMISE 13.11, אבל המקבילה העברית לא:
«אשלח את החשבונית ואת התשלום ביום שישי» / «אשלח את החשבונית ואת הכסף ביום שישי» ⇒ UNKNOWN; «אשלח את הקבלה ואת
הכסף ביום שישי» ⇒ COPY_REQUEST — הבטחת התשלום עם המועד אבדה (קיים לפני 980).
(ב) «I'll send you the payment receipt on Friday» / «…a payment receipt…» ⇒ PROMISE 13.11 — אישור על תשלום, לא תשלום
(«the receipt» לבד כבר תוקן ב-980).
בקרות: «I'll send the invoice and the payment on Friday» / «אשלח את הכסף ביום שישי» ⇒ PROMISE 13.11.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="PPPPPPPPPPPPPPPPPPPPP: «אשלח את החשבונית ואת התשלום ביום שישי» ⇒ UNKNOWN")
@pytest.mark.parametrize("text", ["אשלח את החשבונית ואת התשלום ביום שישי", "אשלח את הקבלה ואת הכסף ביום שישי"])
def test_he_document_and_money_is_promise(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and str(d.promise_date) == "2026-11-13", (d.intent, d.promise_date)


@pytest.mark.xfail(strict=True, reason="PPPPPPPPPPPPPPPPPPPPP: «the payment receipt» ⇒ PROMISE")
@pytest.mark.parametrize("text", ["I'll send you the payment receipt on Friday"])
def test_payment_receipt_not_promise(text):
    assert _d(text).intent is not Intent.PROMISE


@pytest.mark.parametrize("text", ["I'll send the invoice and the payment on Friday", "אשלח את הכסף ביום שישי"])
def test_control_send_money_promise(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and str(d.promise_date) == "2026-11-13"


def test_control_receipt_alone_not_promise():
    assert _d("I'll send you the receipt on Friday").intent is not Intent.PROMISE
