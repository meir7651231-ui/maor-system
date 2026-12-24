"""מנהל 982 · מבקר 801 (PPPPPPPPPPPPPPPPPPPPP 🟠) — מסמך **ועוד** כסף בעברית = הבטחת תשלום; אישור-על-תשלום ≠ תשלום.

(א) לפני: «אשלח את החשבונית ואת התשלום ביום שישי» ⇒ UNKNOWN, «אשלח את הקבלה ואת הכסף ביום שישי» ⇒ COPY_REQUEST —
    ההבטחה עם המועד אבדה והתזכורות המשיכו. אחרי: PROMISE 13.11 (היום בבדיקה = יום ראשון 8.11.2026).
(ב) לפני: «I'll send you the payment receipt / a payment receipt / the transfer confirmation on Friday» ⇒ PROMISE 13.11
    (השהיית תזכורות למי שהבטיח/ה רק אישור). אחרי: לא הבטחה, בלי מועד.
ננעל שלא השתנה: מסמך לבד בעברית, שלילה, «send the payment / the transfer / a payment» (כסף).
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text,date", [
    ("אשלח את החשבונית ואת התשלום ביום שישי", "2026-11-13"),
    ("אשלח את החשבונית ואת הכסף ביום שישי", "2026-11-13"),
    ("אשלח את הקבלה ואת הכסף ביום שישי", "2026-11-13"),
    ("נשלח לכם את החשבונית עם התשלום ביום שישי", "2026-11-13"),
    ("אשלח לכם את האישור וגם את הצ'ק ביום שישי", "2026-11-13"),
    ("אשלח את החשבונית החתומה ואת הכסף מחר", "2026-11-09"),
    ("אעביר את הטופס יחד עם התשלום מחר", "2026-11-09"),
])
def test_he_document_plus_money_is_promise(text, date):
    d = _d(text)
    assert d.intent is Intent.PROMISE and str(d.promise_date) == date, (d.intent, d.promise_date)


@pytest.mark.parametrize("text", [
    "אשלח את החשבונית ביום שישי",
    "אשלח את הקבלה ביום שישי",
    "אשלח את אישור התשלום ביום שישי",
    "לא אשלח את החשבונית ואת הכסף",
])
def test_he_document_alone_or_negated_not_promise(text):
    d = _d(text)
    assert d.intent is not Intent.PROMISE and d.promise_date is None, (d.intent, d.promise_date)


@pytest.mark.parametrize("text", [
    "I'll send you the payment receipt on Friday",
    "I'll send a payment receipt on Friday",
    "I'll send the payment confirmation on Friday",
    "I'll send the transfer confirmation tomorrow",
    "We'll send the deposit slip on Friday",
    "my accountant will send the payment receipt tomorrow",
])
def test_en_proof_of_payment_not_promise(text):
    d = _d(text)
    assert d.intent is not Intent.PROMISE and d.promise_date is None, (d.intent, d.promise_date)


@pytest.mark.parametrize("text,date", [
    ("I'll send the payment on Friday", "2026-11-13"),
    ("I'll send a payment on Friday", "2026-11-13"),
    ("I'll send the transfer tomorrow", "2026-11-09"),
    ("we'll send the wire on Friday", "2026-11-13"),
    ("I'll send the payment receipt and the money on Friday", "2026-11-13"),
    ("I'll send the receipt and the payment on Friday", "2026-11-13"),
    ("my accountant will send the payment tomorrow", "2026-11-09"),
    ("אשלח את הכסף ביום שישי", "2026-11-13"),
    ("אשלח את התשלום ביום שישי", "2026-11-13"),
])
def test_money_still_promise(text, date):
    d = _d(text)
    assert d.intent is Intent.PROMISE and str(d.promise_date) == date, (d.intent, d.promise_date)
