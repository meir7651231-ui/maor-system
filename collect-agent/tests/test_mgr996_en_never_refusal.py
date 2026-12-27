"""מנהל 996 (מבקר 814 · CCCCCCCCCCCCCCCCCCCCCC 🟠): סירוב מוחלט באנגלית עם «never» / «no way» ⇒ DISPUTE.

היה: UNKNOWN — בלי השהיה, התזכורות ממשיכות מול מי שכתב/ה «I will never pay», ובעל העסק לא מקבל התרעת מחלוקת.
עכשיו: כשההודעה כולה צורת סירוב סגורה בגוף ראשון ⇒ אותה החלטה כמו «I won't pay» + תג `en_never_refusal`.
הבקרות נועלות את מה שלא השתנה (נבדק לפני ואחרי השינוי).
"""
import pytest

from app.conversation import EN_NEVER_REFUSAL_TAG_996, Escalation, Intent, Stop, respond
from evals.harness import build_ctx

REFUSALS = [
    "I will never pay", "I'll never pay this", "I'm never paying this", "I won't ever pay", "no way I'm paying",
    "you will never get a penny from me", "forget it, not paying", "never paying you", "we will never pay you",
    "I'm never going to pay this", "I am never gonna pay", "no way am I paying this",
    "there's no way I'm paying for this", "not a chance I'm paying", "you'll never see a cent",
    "you won't get a dime from me", "I WILL NEVER PAY!!!", "i'll never pay.", "No, I will never pay this invoice",
    "I would never pay that", "we won't ever pay this bill", "no way I'm ever paying this",
]

# (טקסט, הכוונה שהייתה לפני השינוי ונשארה)
UNCHANGED = [
    ("I'll never pay late again", Intent.UNKNOWN), ("I will never pay late", Intent.UNKNOWN),
    ("I thought I'd never pay this off", Intent.UNKNOWN), ("I never paid late", Intent.UNKNOWN),
    ("I'll never forget your help", Intent.UNKNOWN), ("I'm broke, I'll never pay this", Intent.CANT_PAY),
    ("no way I'm not paying by Friday", Intent.PROMISE), ("there's no way I'll pay before Friday", Intent.PROMISE),
    ("no way I'll pay tomorrow", Intent.DISPUTE), ("never mind, I'll pay tomorrow", Intent.PROMISE),
    ("I'd never not pay", Intent.UNKNOWN), ("no way, I already paid", Intent.PAID_CLAIM),
    ("I will never pay more than 500", Intent.UNKNOWN),
    # «my husband will never pay this» הוצא: ⚖️ משפט §23 (מומלץ) — מאוחד לעברית ⇒ DISPUTE + השהיה (גבי מנוע 27.12)

    ("she will never pay", Intent.DISPUTE),  # משפט 26.12 §23 פתח את הנעילה ⇒ tests/test_mgr1038_legal_s23_s24.py
    ("forget it", Intent.UNKNOWN),
    ("I can never pay this", Intent.UNKNOWN), ("I could never pay that much", Intent.UNKNOWN),
    ("I can never pay on time, sorry", Intent.UNKNOWN), ("never pay attention to these messages", Intent.UNKNOWN),
    ("I never pay", Intent.UNKNOWN), ("will I never pay this off?", Intent.UNKNOWN),
    ("I won't pay", Intent.DISPUTE), ("I refuse to pay", Intent.DISPUTE), ("לעולם לא אשלם לכם", Intent.DISPUTE),
]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", REFUSALS)
def test_never_refusal_is_dispute_with_pause_and_card(text):
    d = _d(text)
    assert d.intent is Intent.DISPUTE, (d.intent, d.tags)
    assert EN_NEVER_REFUSAL_TAG_996 in d.tags
    assert d.stop is Stop.PAUSE and d.escalate is Escalation.URGENT
    assert d.auto_send is False   # אנגלית בלי תבנית מאושרת ⇒ בעל העסק שולח
    assert d.promise_date is None


def test_owner_card_quotes_the_real_message_not_the_canonical_one():
    d = _d("you will never get a penny from me")
    assert "you will never get a penny from me" in d.owner_summary
    assert "I won't pay" not in d.owner_summary


@pytest.mark.parametrize("text,intent", UNCHANGED)
def test_unchanged(text, intent):
    d = _d(text)
    assert d.intent is intent, (d.intent, d.tags)
    assert EN_NEVER_REFUSAL_TAG_996 not in d.tags


def test_same_decision_as_plain_refusal_except_tag_and_quote():
    a, b = _d("I will never pay"), _d("I won't pay")
    assert (a.intent, a.stop, a.escalate, a.next_state, a.reply, a.owner_actions) == \
           (b.intent, b.stop, b.escalate, b.next_state, b.reply, b.owner_actions)
