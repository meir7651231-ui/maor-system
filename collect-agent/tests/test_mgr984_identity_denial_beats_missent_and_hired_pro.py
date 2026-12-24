"""מנהל 984 — שני תיקונים:

(1) מבקר 803 🔴 (רגרסיה מ-982): הכחשת זהות מפורשת גוברת על «תשלום ליעד שגוי». «I sent the check to the wrong address,
    I am not Dana» נקרא PAID_CLAIM + השהיה ⇒ אחרי ההשהיה הגבייה חוזרת אל אדם זר. עכשיו: WRONG_PERSON + הסרה לצמיתות.
(2) מבקר 802 🟠 (שארית 981): בעל-מקצוע שהלקוח/ה עצמו/ה שכר/ה («הטכנאי ששכרתי», «the plumber I called») אינו «צד של
    העסק» ⇒ ההבטחה והמועד נשארים; ו-«the product I bought from you» ⇒ תנאי שתלוי בעסק (כמו בעברית).
"""
import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx


def _d(text, name="דנה כהן"):
    return respond(text, build_ctx({"total": 120000, "name": name}))


# ── (1) הכחשת זהות + יעד שגוי ⇒ «מספר שגוי» ──
NOT_DEBTOR = [
    "I sent the check to the wrong address, I am not Dana",
    "i sent the check to the wrong address, i am not dana",
    "I'm not Dana, I sent the check to the wrong address",
    "I never heard of Dana, I sent the money to the wrong person",
    "I don't know Dana, the payment went to the wrong address",
    "This isn't Dana. I sent the money to the wrong person",
    "who is Dana? the payment went to the wrong person",
    "wrong number, I sent the check to the wrong address",
    "אני לא דנה, שלחתי את הצ'ק לכתובת לא נכונה",
    "לא מכיר שום דנה, העברתי לחשבון הלא נכון",
    "שילמתי לחשבון הלא נכון, זה לא המספר שלי",
]


@pytest.mark.parametrize("text", NOT_DEBTOR)
def test_identity_denial_wins(text):
    d = _d(text)
    assert d.intent is Intent.WRONG_PERSON and d.stop is Stop.PERMANENT, (d.intent, d.stop, d.tags)
    assert "paid_wrong_account" not in d.tags and "missent_payment_unclear" not in d.tags


# שם החייב/ת מופיע, אבל לא כהכחשת זהות ⇒ נשאר «תשלום ליעד שגוי» (797 / 862)
STILL_MISSENT = [
    "I sent the check to the wrong address",
    "the payment went to the wrong address",
    "the money went to the wrong person",
    "I sent the check to the wrong address, sorry",
    "I sent the check to the wrong address but I am Dana",
    "Dana here, I sent the check to the wrong address",
    "I sent the check to the wrong address, tell Dana",
    "I sent the check to the wrong address - not Dana's fault",
    "I sent the check to the wrong address, it is not Dana's address",
    "I sent the check to the wrong address. Dana is not home",
    "I am not sure, I sent the check to the wrong address",
    "שלחתי את הצ'ק לכתובת לא נכונה",
    "העברתי לחשבון של מישהו אחר בטעות",
    "לא דנה שילמה, אני שילמתי לחשבון הלא נכון",
]


@pytest.mark.parametrize("text", STILL_MISSENT)
def test_missent_payment_unchanged(text):
    d = _d(text)
    assert d.intent is Intent.PAID_CLAIM and "paid_wrong_account" in d.tags and d.stop is not Stop.PERMANENT, \
        (d.intent, d.stop, d.tags)


def test_missent_then_promise_unchanged():
    d = _d("the check went to the wrong address, I'll send a new one tomorrow")
    assert d.intent is Intent.PROMISE and "paid_wrong_account" in d.tags


def test_question_form_unchanged_983():
    d = _d("did the payment go to the wrong address?")
    assert d.intent is Intent.UNKNOWN and "missent_payment_unclear" in d.tags


def test_latin_customer_name():
    d = _d("I'm not Dana, I sent the check to the wrong address", name="Dana Cohen")
    assert d.intent is Intent.WRONG_PERSON and d.stop is Stop.PERMANENT


# ── (2) בעל-מקצוע שהלקוח/ה שכר/ה ──
OWN_PRO = [
    "אשלם מחר כשהטכנאי ששכרתי יסיים",
    "אשלם מחר כשהמתקין שהבאתי יסיים",
    "I will pay tomorrow when the technician I hired finishes",
    "I will pay tomorrow when the plumber I called finishes",
    "I will pay tomorrow once the contractor we hired is done",
    "I will pay tomorrow when the product sells",
    "I will pay tomorrow when the products I ordered for my shop arrive",
]


@pytest.mark.parametrize("text", OWN_PRO)
def test_own_hired_pro_keeps_promise_date(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and "conditional_promise" not in d.tags
    assert str(d.promise_date) == "2026-11-09", d.promise_date


BIZ_SIDE = [
    "I will pay tomorrow when the product I bought from you arrives",
    "I will pay tomorrow when the products arrive",
    "I will pay when the technician you sent finishes",
    "I will pay tomorrow when the technician finishes",
    "I will pay tomorrow when the technician I hired from you finishes",
    "I will pay tomorrow when the technician I booked with you finishes",
    "אשלם מחר כשהטכנאי ששכרתי מכם יסיים",
    "אשלם מחר כשהטכנאי שהזמנתי יגיע",
    "אשלם מחר כשהטכנאי ששלחתם יסיים",
    "אשלם מחר כשהמוצר שקניתי מכם יגיע",
]


@pytest.mark.parametrize("text", BIZ_SIDE)
def test_business_side_condition_stays_conditional(text):
    d = _d(text)
    assert "conditional_promise" in d.tags and d.promise_date is None, (d.tags, d.promise_date)
