"""מנהל 1077 · שאריות 1076 (א)–(ד) + 1075 (ג): עוד ניסוחים קצרים שיצאו «❓ לא זיהיתי».

כל ניסוח נקרא כמו ניסוח קנוני שכבר נקרא נכון. הכלל רץ רק על UNKNOWN נקי ורק כשכל ההודעה היא הביטוי.
"""
import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _same(text, canon, intent):
    d, ref = _d(text), _d(canon)
    assert d.intent is intent and not d.secondary, (d.intent, d.tags)
    assert (d.reply, d.auto_send, d.stop, d.pause_until, d.tags) == \
        (ref.reply, ref.auto_send, ref.stop, ref.pause_until, ref.tags)
    assert not d.auto_send
    assert text in (d.owner_summary or "") and canon not in (d.owner_summary or "")
    return d


@pytest.mark.parametrize("text", [
    "I don't know this charge", "we do not know this invoice", "hi, I dont know that bill.",
    "I don't recognize this charge, please send details", "I don't recognize this charge. can you send details?",
    "I didn't recognise this invoice, send me more info please", "we don't know this bill, please send details",
])
def test_en_unknown_charge_is_dispute(text):
    assert _same(text, "this is not my debt", Intent.DISPUTE).stop is Stop.PAUSE


@pytest.mark.parametrize("text", [
    "I don't know what this charge is", "I have no idea what this charge is", "no idea what this bill is",
    "we don't know what this invoice is for", "what charge is this", "what bill is this?", "which invoice is that",
])
def test_en_what_charge_is_copy_request(text):
    _same(text, "what is this charge?", Intent.COPY_REQUEST)


@pytest.mark.parametrize("text", [
    "לא יודע מה החיוב הזה", "לא יודעת מה החשבונית הזאת", "אני לא יודע מה זה הכסף הזה", "שלום, לא יודעים מה החוב הזה",
    "מה זה הכסף הזה", "מה זה הכסף הזה?", "מה זה החשבון הזה", "מה זה התשלום הזה?",
])
def test_he_what_charge_is_copy_request(text):
    _same(text, "מה זה החיוב הזה?", Intent.COPY_REQUEST)


@pytest.mark.parametrize("text", [
    "where can I see the invoice", "where can I find the invoice?", "where is the invoice?", "where's my bill",
    "can I see the invoice?", "could we get the invoice please",
    "show me the invoice", "please show me the bill", "I want to see the invoice",
    "we'd like to view the invoice please",
])
def test_en_where_is_invoice_is_copy_request(text):
    _same(text, "send me the invoice", Intent.COPY_REQUEST)


@pytest.mark.parametrize("text", [
    "איפה החשבונית", "איפה החשבונית?", "איפה אפשר לראות את החשבונית", "איפה רואים את החשבונית?",
    "אפשר לראות את החשבונית", "אפשר לראות את החשבונית בבקשה?",
])
def test_he_where_is_invoice_is_copy_request(text):
    _same(text, "תשלחו לי את החשבונית", Intent.COPY_REQUEST)


@pytest.mark.parametrize("text", ["מה הקישור", "יש קישור", "יש לינק לתשלום", "היי, מה הלינק"])
def test_he_link_without_question_mark(text):
    _same(text, "מה הקישור?", Intent.HOW_TO_PAY)


@pytest.mark.parametrize("text", [
    "where is the link? it does not work", "where is the link, it doesn't work",
    "where is my link. it isn't working", "where's the link? it doesn't work",
])
def test_en_where_link_plus_broken_is_payment_failed(text):
    d = _same(text, "the link does not work", Intent.HOW_TO_PAY)
    assert "payment_failed" in d.tags


@pytest.mark.parametrize("text,intent", [
    ("I don't know this number", Intent.UNKNOWN), ("I don't know", Intent.UNKNOWN), ("לא יודע", Intent.UNKNOWN),
    ("I don't know you", Intent.WRONG_PERSON), ("אין קישור", Intent.UNKNOWN),
    ("I don't know this charge, I paid", Intent.PAID_CLAIM),
    ("I don't know what this charge is but I'll pay tomorrow", Intent.PROMISE),
    ("what charge is this, I paid", Intent.PAID_CLAIM),
    ("לא יודע מה החיוב הזה, שילמתי כבר", Intent.PAID_CLAIM), ("מה זה הכסף הזה ששילמתי", Intent.PAID_CLAIM),
    ("where is the invoice I paid", Intent.PAID_CLAIM), ("איפה החשבונית ששילמתי", Intent.PAID_CLAIM),
    ("I don't recognize this number, please send details", Intent.UNKNOWN),
    ("where is the link? I lost my job", Intent.CANT_PAY),
    ("show me the invoice I paid", Intent.PAID_CLAIM), ("I want to see you", Intent.UNKNOWN),
    ("I don't know this bill, please send a breakdown", Intent.COPY_REQUEST),
])
def test_not_widened(text, intent):
    assert _d(text).intent is intent
