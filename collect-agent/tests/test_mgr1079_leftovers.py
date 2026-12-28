"""מנהל 1079 · שאריות 1078 (ה) + (א) + (ד): שלושה ניסוחים באנגלית שנקראו לא נכון + מבקר 886.

(ה) «I can't pay this, it's not mine» נקרא כקושי (טיוטת פריסה על חוב שהלקוח מכחיש); «it's not mine» לבד ⇒ «❓».
(א) «the link? it is broken» (בלי «where is») נקרא כמחלוקת דחופה.
(ד) «I can't make the payment» / «unable to make payment» / «I can not pay this month» ⇒ «❓».
כל ניסוח נקרא כמו ניסוח קנוני שכבר נקרא נכון. הכלל רץ רק כשכל ההודעה היא הביטוי.
"""
import pytest

from app.conversation import Escalation, Intent, Stop, respond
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
    "it's not mine", "its not mine", "this is not mine", "this isn't mine", "that's not mine", "hi, that's not mine.",
    "it ain't mine",
])
def test_en_not_mine_alone_is_dispute(text):
    d = _same(text, "this is not my debt", Intent.DISPUTE)
    assert d.stop is Stop.PAUSE and d.escalate is Escalation.URGENT and not d.secondary


@pytest.mark.parametrize("text", [
    "I can't pay this, it's not mine", "I can't pay, it isn't mine", "I cannot pay it. this is not mine",
    "I won't be able to pay this, it's not mine", "we will not be able to pay that, it's not mine",
    "I'm not able to pay this because it's not mine", "unable to pay this, that's not mine",
])
def test_en_cant_pay_not_mine_is_dispute_not_plan(text):
    # היה: קושי + טיוטת פריסה. חוב שהלקוח מכחיש לא מקבל הצעת פריסה — הוא נעצר ועולה לבעל העסק.
    d = _same(text, "I can't pay this, this is not my debt", Intent.DISPUTE)
    assert d.stop is Stop.PAUSE and d.escalate is Escalation.URGENT
    assert d.secondary == (Intent.CANT_PAY,)


@pytest.mark.parametrize("text", [
    "the link? it is broken", "the link? it's broken", "your link? it's broken", "the payment link? it won't open",
    "the link? it doesn't work", "this link... it isn't loading", "where's the link? it's broken",
    "ugh, the link? it will not open!",
])
def test_en_link_then_fault_is_payment_fault(text):
    d = _same(text, "the link won't open", Intent.HOW_TO_PAY)
    assert "payment_failed" in d.tags and d.stop is Stop.NONE and d.escalate is not Escalation.URGENT


@pytest.mark.parametrize("text,canon", [
    ("I can't make the payment", "I can't pay"),
    ("we won't be able to make the payment this month", "I can't pay this month"),
    ("unable to make payment", "I can't pay"),
    ("we are unable to make the payment this month", "I can't pay this month"),
    ("cannot make payment right now", "I can't pay right now"),
    ("I can't make the payments anymore", "I can't pay anymore"),
    ("hi, I'm not able to make a payment today, sorry.", "I can't pay today"),
    ("I can not pay this month", "I can't pay this month"),
    ("we can not pay it", "I can't pay"),
])
def test_en_cant_make_payment_is_cant_pay(text, canon):
    d = _same(text, canon, Intent.CANT_PAY)
    assert d.stop is Stop.PAUSE and not d.secondary


@pytest.mark.parametrize("text,intent", [
    # «not mine» שאינו הכחשת חוב, או שיש אחריו משהו אחר
    ("it's not mine to decide", Intent.UNKNOWN),
    ("not mine", Intent.UNKNOWN),
    ("it's not mine, I'm her sister", Intent.WRONG_PERSON),
    ("it's not mine, I already paid", Intent.PAID_CLAIM),
    ("I can't pay this, it's not mine, I'm her sister", Intent.WRONG_PERSON),
    # «it is broken» בלי קישור / עם טענה נוספת ⇒ מחלוקת, כמו קודם
    ("it is broken", Intent.DISPUTE),
    ("the product? it is broken", Intent.DISPUTE),
    ("the link? it is broken and I never ordered this", Intent.DISPUTE),
    # הבטחה / טענת תשלום / הסרה גוברות
    ("I can't make the payment until Friday", Intent.PROMISE),
    ("I won't be able to make the payment until Friday", Intent.PROMISE),
    ("unable to make the payment, I already paid", Intent.PAID_CLAIM),
    ("I can't make the payment, stop texting me", Intent.OPT_OUT),
    # לא נגענו
    ("I can't make it", Intent.UNKNOWN),
    ("I can not pay you ever", Intent.UNKNOWN),
])
def test_unchanged(text, intent):
    assert _d(text).intent is intent


def test_not_mine_dispute_never_auto_sends_and_no_plan_offer():
    d = _d("I can't pay this, it's not mine")
    assert not d.auto_send and d.intent is not Intent.CANT_PAY and d.intent is not Intent.PLAN_REQUEST


@pytest.mark.parametrize("text,canon", [
    ("אני רוצה חשבונית", "תשלחו לי את החשבונית"),
    ("אני צריכה את החשבונית", "תשלחו לי את החשבונית"),
    ("היי, אנחנו רוצים לראות את החשבונית.", "תשלחו לי את החשבונית"),
    ("רוצה לקבל חשבונית מס בבקשה", "תשלחו לי את החשבונית"),
    ("לפני שאני משלם אני רוצה חשבונית", "תשלחו לי את החשבונית לפני שאני משלם"),
    ("אני צריך חשבונית לפני שאני משלם", "תשלחו לי את החשבונית לפני שאני משלם"),
    ("אני רוצה לראות את החשבונית לפני התשלום", "תשלחו לי את החשבונית לפני שאני משלם"),
])
def test_he_want_invoice_is_copy_request_886(text, canon):
    assert not _same(text, canon, Intent.COPY_REQUEST).secondary


@pytest.mark.parametrize("text,intent", [
    ("אני רוצה חשבונית, לא קיבלתי כלום", Intent.DISPUTE),
    ("אני רוצה חשבונית, שילמתי כבר", Intent.PAID_CLAIM),
    ("אני רוצה", Intent.UNKNOWN),
])
def test_he_want_invoice_unchanged_886(text, intent):
    assert _d(text).intent is intent


@pytest.mark.xfail(strict=True, reason="שארית 1079 (א): «not mine to pay» אחרי «I can't pay this» עדיין נקרא כקושי")
def test_leftover_not_mine_to_pay():
    assert _d("I can't pay this, it's not mine to pay").intent is Intent.DISPUTE
