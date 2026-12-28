"""מנהל 1078 · שאריות 1069 (א) + 1075 (א) + 1071 (א) + 1077 (א): ארבעה ניסוחים קצרים שנקראו לא נכון.

כל ניסוח נקרא כמו ניסוח קנוני שכבר נקרא נכון. הכלל רץ רק כשכל ההודעה היא הביטוי.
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


@pytest.mark.parametrize("text,canon", [
    ("I won't be able to pay", "I can't pay"),
    ("I won't be able to pay this week", "I can't pay this week"),
    ("we will not be able to pay this month", "I can't pay this month"),
    ("wont be able to pay right now", "I can't pay right now"),
    ("hi, I won't be able to pay it today, sorry.", "I can't pay it today"),
    ("I'm not able to pay", "I can't pay"),
    ("we are not able to pay this week", "I can't pay this week"),
])
def test_en_wont_be_able_is_cant_pay(text, canon):
    assert _same(text, canon, Intent.CANT_PAY).stop is Stop.PAUSE


@pytest.mark.parametrize("text,canon", [
    ("לא מצליח לשלם כבר חודשיים", "לא יכול לשלם כבר חודשיים"),
    ("כבר חצי שנה אני לא מצליחה לשלם", "לא יכול לשלם כבר חצי שנה"),
    ("לא מצליחים לשלם את החוב כבר 3 חודשים", "לא יכול לשלם כבר 3 חודשים"),
    ("היי, לא מצליח לשלם כבר שנה.", "לא יכול לשלם כבר שנה"),
    ("לא מצליחה לשלם כבר הרבה זמן", "לא יכול לשלם כבר הרבה זמן"),
])
def test_he_try_fail_for_months_is_cant_pay(text, canon):
    assert _same(text, canon, Intent.CANT_PAY).stop is Stop.PAUSE


@pytest.mark.parametrize("text,canon", [
    ("מה לעזאזל עם הקישור?", "מה עם הקישור?"),
    ("מה לעזאזל עם הלינק", "מה עם הלינק?"),
    ("היי, מה לעזאזל קורה עם הלינק לתשלום", "מה קורה עם הלינק לתשלום?"),
])
def test_he_hell_with_the_link_is_link_question(text, canon):
    assert "abusive" not in _same(text, canon, Intent.HOW_TO_PAY).tags


@pytest.mark.parametrize("text", [
    "where's the payment link? it won't open", "where is the link? it won't open",
    "where is the payment link? it doesn't open", "where's the link? it is broken",
    "ugh, where is the link, it isn't loading", "where is my link? the link will not load.",
])
def test_en_link_ask_with_fault_is_payment_failed(text):
    assert "payment_failed" in _same(text, "the link won't open", Intent.HOW_TO_PAY).tags


@pytest.mark.parametrize("text,canon", [
    ("I want to see the invoice before I pay tomorrow", "send me the invoice before I pay tomorrow"),
    ("I want to check the invoice before I pay", "send me the invoice before I pay"),
    ("let me see the invoice before paying", "send me the invoice before I pay"),
    ("I need to see the invoice before I pay it", "send me the invoice before I pay"),
    ("hi, can I review the bill first before payment?", "send me the invoice before I pay"),
])
def test_en_see_invoice_before_pay_is_copy_request(text, canon):   # מבקר 885
    _same(text, canon, Intent.COPY_REQUEST)


@pytest.mark.parametrize("text,intent", [
    ("I want to see the invoice before I pay, this is not my debt", Intent.DISPUTE),
    ("I want to see the invoice before I pay, I already paid half", Intent.PAID_CLAIM),
    ("I want to see the refund before I pay", Intent.UNKNOWN),
    ("I won't be able to pay until Friday", Intent.PROMISE),
    ("I won't be able to pay but I'll pay tomorrow", Intent.PROMISE),
    ("I won't be able to pay, I already paid", Intent.PAID_CLAIM),
    ("I won't be able to pay, stop texting me", Intent.OPT_OUT),
    ("I won't be able to pay you ever", Intent.UNKNOWN),
    ("לא מצליח לשלם", Intent.UNKNOWN),                 # נעילת 730: לא ברור אם כסף או תקלה
    ("לא מצליח לשלם היום", Intent.UNKNOWN),
    ("לא מצליח לשלם כבר שבוע", Intent.UNKNOWN),        # ימים / שבוע — יכול להיות תקלה בקישור
    ("לא מצליח לשלם כבר יומיים", Intent.UNKNOWN),
    ("כבר חודשיים לא מצליח לשלם כבר שנה", Intent.UNKNOWN),
    ("לא מצליח לשלם כבר חודשיים ולא אשלם", Intent.DISPUTE),
    ("מה לעזאזל עם הקישור? גנבים", Intent.ABUSIVE),
    ("מה לעזאזל עם החשבון שלכם", Intent.ABUSIVE),
    ("לעזאזל עם הקישור", Intent.ABUSIVE),
    ("where is the link? it is broken and I never ordered this", Intent.DISPUTE),
    ("where is the product? it is broken", Intent.DISPUTE),
    ("it is broken", Intent.DISPUTE),
])
def test_unchanged(text, intent):
    assert _d(text).intent is intent
