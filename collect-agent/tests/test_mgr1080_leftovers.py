"""מנהל 1080 · שאריות 1079 (א) + (ג) + (ד) + (ה) + (ז): חמישה ניסוחים שנקראו לא נכון.

(א) «I can't pay this, it's not mine to pay» נקרא כקושי (טיוטת פריסה על חוב מוכחש);
    «it's not mine to pay» לבד ⇒ «❓».
(ג) «can not pay (this month)» בלי «I / we» ⇒ «❓».
(ד) «the link it is broken» בלי פיסוק ⇒ מחלוקת דחופה; «the link it won't open» ⇒ «❓».
(ה) «לא יכול לבצע את התשלום» / «אין באפשרותי לשלם» ⇒ «❓».
(ז) «let me see the invoice (first)» / «can I see the invoice first» ⇒ «❓».
כל ניסוח נקרא כמו ניסוח קנוני שכבר נקרא נכון. הכלל רץ רק כשכל ההודעה היא הביטוי.
"""
from dataclasses import replace

import pytest

from app.conversation import Escalation, Intent, State, Stop, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _same(text, canon, intent):
    d, ref = _d(text), _d(canon)
    assert d.intent is intent, (d.intent, d.tags)
    assert (d.reply, d.auto_send, d.stop, d.pause_until, d.tags, d.secondary, d.escalate) == \
        (ref.reply, ref.auto_send, ref.stop, ref.pause_until, ref.tags, ref.secondary, ref.escalate)
    assert not d.auto_send
    assert text in (d.owner_summary or "") and canon not in (d.owner_summary or "")
    return d


@pytest.mark.parametrize("text", [
    "it's not mine to pay", "this is not mine to pay", "hi, this isn't mine to pay.", "that's not mine to pay",
])
def test_en_not_mine_to_pay_alone_is_dispute(text):
    d = _same(text, "this is not my debt", Intent.DISPUTE)
    assert d.stop is Stop.PAUSE and d.escalate is Escalation.URGENT and not d.secondary


@pytest.mark.parametrize("text", [
    "I can't pay this, it's not mine to pay", "I cannot pay it. this is not mine to pay",
    "we won't be able to pay that because it's not mine to pay", "unable to pay this, that's not mine to pay",
])
def test_en_cant_pay_not_mine_to_pay_is_dispute_not_plan(text):
    # היה: קושי + טיוטת פריסה. חוב שהלקוח מכחיש לא מקבל הצעת פריסה.
    d = _same(text, "I can't pay this, this is not my debt", Intent.DISPUTE)
    assert d.stop is Stop.PAUSE and d.escalate is Escalation.URGENT
    assert d.secondary == (Intent.CANT_PAY,)


@pytest.mark.parametrize("text,canon", [
    ("can not pay", "I can't pay"),
    ("can not pay this month", "I can't pay this month"),
    ("can not pay it right now, sorry", "I can't pay right now"),
    ("sorry, can not pay this today.", "I can't pay today"),
])
def test_en_bare_can_not_pay_is_cant_pay(text, canon):
    d = _same(text, canon, Intent.CANT_PAY)
    assert d.stop is Stop.PAUSE and not d.secondary


@pytest.mark.parametrize("text", [
    "the link it is broken", "the link it won't open", "your link it doesn't work",
    "this payment link it's not loading", "ugh, the link it's broken!", "my link it will not load",
])
def test_en_link_fault_without_punctuation(text):
    # היה: מחלוקת דחופה («it is broken») או «❓»
    d = _same(text, "the link won't open", Intent.HOW_TO_PAY)
    assert "payment_failed" in d.tags and d.stop is Stop.NONE and d.escalate is not Escalation.URGENT


@pytest.mark.parametrize("text,canon", [
    ("לא יכול לבצע את התשלום", "לא יכול לשלם"),
    ("לא יכולה לבצע את התשלום החודש", "לא יכול לשלם החודש"),
    ("אני לא יכול לבצע תשלום כרגע", "לא יכול לשלם כרגע"),
    ("לא אוכל לבצע את התשלום, מצטער", "לא יכול לשלם"),
    ("היי, אנחנו לא יכולים לבצע את התשלום השבוע.", "לא יכול לשלם השבוע"),
    ("לא מסוגלת לבצע את התשלום היום", "לא יכול לשלם היום"),
    ("אין באפשרותי לשלם", "לא יכול לשלם"),
    ("אין באפשרותי לשלם כרגע", "לא יכול לשלם כרגע"),
    ("אין ביכולתי לבצע את התשלום החודש", "לא יכול לשלם החודש"),
    ("אין באפשרותנו לבצע תשלום בזמן הקרוב", "לא יכול לשלם בזמן הקרוב"),
])
def test_he_cant_do_payment_is_cant_pay(text, canon):
    d = _same(text, canon, Intent.CANT_PAY)
    assert d.stop is Stop.PAUSE and not d.secondary


@pytest.mark.parametrize("text,canon", [
    ("let me see the invoice first", "send me the invoice first"),
    ("let me see the invoice", "send me the invoice"),
    ("let us check the bill", "send me the invoice"),
    ("can I see the invoice first", "send me the invoice first"),
    ("could we look at the invoice first?", "send me the invoice first"),
    ("I want to see the invoice first", "send me the invoice first"),
    ("I'd like to review the invoice first.", "send me the invoice first"),
    ("show me the invoice first please", "send me the invoice first"),
])
def test_en_see_invoice_first_is_copy_request(text, canon):
    d = _same(text, canon, Intent.COPY_REQUEST)
    assert d.stop is Stop.NONE and not d.secondary


@pytest.mark.parametrize("text,intent", [
    # מה שלא חל: הכלל רץ רק כשכל ההודעה היא הביטוי
    ("it's not mine to decide", Intent.UNKNOWN),
    ("it's not mine to pay, I already paid", Intent.PAID_CLAIM),
    ("it's not mine to pay, I'm her sister", Intent.WRONG_PERSON),
    ("it's not mine to pay but I'll pay Friday", Intent.PROMISE),
    ("can not pay you ever", Intent.UNKNOWN),
    ("can not pay until Friday", Intent.PROMISE),
    ("can not pay, not mine", Intent.UNKNOWN),
    ("the product it is broken", Intent.DISPUTE),
    ("the link it is broken and I never ordered this", Intent.DISPUTE),
    ("let me see the invoice, I never got it", Intent.UNKNOWN),
    ("let me see the invoice first, I already paid", Intent.PAID_CLAIM),
    ("let me see the invoice first, stop texting me", Intent.OPT_OUT),
    ("לא מצליח לבצע את התשלום", Intent.UNKNOWN),
    ("לא יכול לבצע את התשלום עד יום שישי", Intent.UNKNOWN),
    ("לא יכול לבצע את התשלום, הקישור לא עובד", Intent.HOW_TO_PAY),
    ("לא יכול לבצע את התשלום, שילמתי כבר", Intent.PAID_CLAIM),
    ("לא יכול לבצע את התשלום, זה לא החוב שלי", Intent.DISPUTE),
    ("לא יכול לבצע את התשלום, תפסיקו לשלוח לי הודעות", Intent.OPT_OUT),
    ("אין באפשרותי לשלם לכם אף פעם", Intent.UNKNOWN),
])
def test_not_applied(text, intent):
    assert _d(text).intent is intent


def test_opted_out_untouched():
    ctx = replace(build_ctx({"total": 120000, "name": "דנה כהן"}), state=State.OPTED_OUT)
    for text in ("לא יכול לבצע את התשלום", "can not pay", "it's not mine to pay", "let me see the invoice first"):
        d = respond(text, ctx)
        assert d.intent not in (Intent.CANT_PAY, Intent.DISPUTE, Intent.COPY_REQUEST) and not d.auto_send


@pytest.mark.xfail(strict=True, reason="שארית 1080 (א): «לא יכול לבצע את התשלום עד יום שישי» ⇒ «❓» (באנגלית — הבטחה)")
def test_leftover_he_cant_do_payment_until():
    assert _d("לא יכול לבצע את התשלום עד יום שישי").intent is Intent.PROMISE
