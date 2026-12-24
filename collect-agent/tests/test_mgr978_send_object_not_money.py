"""מנהל 978 · שארית 977 (ד) 🟠: «I'll send <מסמך> / send it back / send it to <צד שלישי>» נקרא כהבטחת תשלום.

היה: «I'll send you the invoice on Friday», «I'll send it back on Friday», «I'll send it to my accountant on Friday»,
«we'll send the documents tomorrow», «I'll send a complaint on Friday» ⇒ הבטחה עם מועד + השהיית התזכורות —
למי שלא הבטיח/ה לשלם שום דבר.
עכשיו: לא הבטחה, בלי מועד, בלי השהיה. הבדיקה על המושא של «send» חלה על כל תבניות ההבטחה
(«I'll / we'll / he'll / my accountant will / will send»), לא רק על «I'll send» (מבקר 773).
ננעל שלא השתנה: «send it / the money / the payment / a check / the rest / it to you / it to your account» ⇒ הבטחה.
"""
from datetime import date

import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx

# היום בהקשר הבדיקה: יום ראשון 8.11.2026
NOT_PROMISE = [
    # (א) מסמך / פריט שאינו כסף
    ("I'll send you the invoice on Friday", Intent.COPY_REQUEST),
    ("we'll send you the invoice on Friday", Intent.COPY_REQUEST),
    ("will send the invoice tomorrow", Intent.COPY_REQUEST),
    ("my accountant will send you the invoice on Friday", Intent.COPY_REQUEST),
    ("I'll send the invoice to accounting on Friday", Intent.COPY_REQUEST),
    ("I'll send you the bill on Friday", Intent.UNKNOWN),
    ("I'll send you a statement on Friday", Intent.UNKNOWN),
    ("I'll send you my answer on Friday", Intent.UNKNOWN),
    ("I'll send a complaint on Friday", Intent.UNKNOWN),
    ("I'll send a formal complaint tomorrow", Intent.UNKNOWN),
    ("I'll send a legal letter on Friday", Intent.UNKNOWN),
    ("I'll send you a lawyer's letter on Friday", Intent.LEGAL),
    ("we'll send the documents tomorrow", Intent.UNKNOWN),
    ("he'll send the form on Friday", Intent.UNKNOWN),
    # (ב) החזרה
    ("I'll send it back on Friday", Intent.UNKNOWN),
    ("I'll send it back to you on Friday", Intent.UNKNOWN),
    ("I'll send it right back on Friday", Intent.UNKNOWN),
    ("I'll send them back tomorrow", Intent.UNKNOWN),
    ("I'll send the goods back on Friday", Intent.UNKNOWN),
    ("we'll send it back on Monday", Intent.UNKNOWN),
    ("will send it back tomorrow", Intent.UNKNOWN),
    ("I'm going to send it back tomorrow", Intent.UNKNOWN),
    # (ג) העברה לצד שלישי
    ("I'll send it to my accountant on Friday", Intent.UNKNOWN),
    ("I'll send it to my bookkeeper tomorrow", Intent.UNKNOWN),
    ("I'll send it to my boss for approval tomorrow", Intent.UNKNOWN),
    ("I'll send it to accounts payable on Friday", Intent.UNKNOWN),
    ("I'll send it to our finance department tomorrow", Intent.UNKNOWN),
    ("I'll send it to head office on Monday", Intent.UNKNOWN),
    ("we will send it to our accountant tomorrow", Intent.UNKNOWN),
    ("I'll send it to my lawyer on Friday", Intent.LEGAL),
]

# נעול: הבטחה עם מועד גם לפני 978
STILL_PROMISE = [
    ("I'll send it on Friday", date(2026, 11, 13)),
    ("I'll send the money on Friday", date(2026, 11, 13)),
    ("I'll send the payment tomorrow", date(2026, 11, 9)),
    ("I'll send you the money on Friday", date(2026, 11, 13)),
    ("I'll send it over tomorrow", date(2026, 11, 9)),
    ("I'll send it to you on Friday", date(2026, 11, 13)),
    ("I'll send it to your account on Friday", date(2026, 11, 13)),
    ("I'll send you a check on Friday", date(2026, 11, 13)),
    ("I'll send the check tomorrow", date(2026, 11, 9)),
    ("I'll send a bank transfer tomorrow", date(2026, 11, 9)),
    ("I'll send it by bank transfer on Friday", date(2026, 11, 13)),
    ("I'll send it via bit tomorrow", date(2026, 11, 9)),
    ("I'll send the rest on Friday", date(2026, 11, 13)),
    ("I'll send everything tomorrow", date(2026, 11, 9)),
    ("I'll send the money back on Friday", date(2026, 11, 13)),
    ("I'll send the invoice payment on Friday", date(2026, 11, 13)),
    ("I'll send the invoice amount on Friday", date(2026, 11, 13)),
    ("I'll send payment for the invoice on Friday", date(2026, 11, 13)),
    ("we'll send it on Monday", date(2026, 11, 9)),
    ("will send it tomorrow", date(2026, 11, 9)),
    ("my accountant will send it on Friday", date(2026, 11, 13)),
    ("I'm sending it on Friday", date(2026, 11, 13)),
    ("there's no way I won't send it on Friday", date(2026, 11, 13)),
]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text,intent", NOT_PROMISE)
def test_send_non_money_object_is_not_a_promise(text, intent):
    d = _d(text)
    assert d.intent is intent
    assert d.promise_date is None
    assert d.stop is not Stop.PAUSE or intent is Intent.LEGAL


@pytest.mark.parametrize("text,when", STILL_PROMISE)
def test_send_money_still_promise_with_date(text, when):
    d = _d(text)
    assert d.intent is Intent.PROMISE
    assert d.promise_date == when
    assert d.stop is Stop.PAUSE


def test_guard_is_shared_by_all_send_patterns():
    """הגנת-מקור: «send» לא חוזר לרשימת פועלי ההבטחה בלי בדיקת המושא."""
    import pathlib
    import re
    src = pathlib.Path(__file__).resolve().parents[1].joinpath("app", "conversation.py").read_text(encoding="utf-8")
    start = src.index("    Intent.PROMISE: _rx(")
    block = src[start: src.index("    Intent.COPY_REQUEST: _rx(", start)]
    assert block.count("_SEND_NOT_MONEY_978") == 4
    assert not re.search(r"\(\?:[a-z|\\+ ]*\bsend\|", block)


@pytest.mark.xfail(strict=True, reason="שארית 978 (א): «send you the receipt / proof of payment» — אישור, לא מועד")
@pytest.mark.parametrize("text", ["I'll send you the receipt on Friday", "I'll send you proof of payment tomorrow"])
def test_residue_receipt_is_not_a_dated_promise(text):
    assert _d(text).intent is not Intent.PROMISE


@pytest.mark.xfail(strict=True, reason="שארית 978 (ב): «I'll send you the invoice» ⇒ בקשת עותק שלא התבקשה")
def test_residue_send_you_the_invoice_is_not_copy_request():
    assert _d("I'll send you the invoice on Friday").intent is not Intent.COPY_REQUEST
