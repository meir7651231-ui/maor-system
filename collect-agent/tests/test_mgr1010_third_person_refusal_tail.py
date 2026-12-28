"""מנהל 1010 (מבקר 825 · NNNNNNNNNNNNNNNNNNNNNN 🟠, שארית 1008): סירוב בגוף שלישי עם תואר / המשך סגור ⇒ DISPUTE + השהיה.

היה: «he still refuses to pay» / «my husband refuses to pay for it» / «he refuses to pay because the work was bad» /
«הוא עדיין מסרב לשלם» / «בעלי מסרב לשלם על זה» ⇒ UNKNOWN — בלי התרעה, התזכורות ממשיכות.
"""
import pytest

from app.conversation import THIRD_REFUSAL_TAG_1008, Intent, Stop, respond
from evals.harness import build_ctx

REFUSALS = [
    "he still refuses to pay", "she absolutely refuses to pay", "my husband refuses to pay for it",
    "he refuses to pay because the work was bad", "she refuses to pay anything",
    "My wife flatly refuses to pay a penny",
    "they are still refusing to pay you a penny", "she refuses to pay for the work.", "he refused to pay at all",
    "הוא עדיין מסרב לשלם", "בעלי מסרב לשלם על זה", "אשתי מסרבת לשלם אגורה", "היא בכלל מסרבת לשלם",
    "הם מסרבים לשלם על העבודה", "אני מסרבת לשלם שום דבר", "הוא מסרב לשלם כלום!",
]

# (טקסט, הכוונה שהייתה לפני השינוי ונשארה)
UNCHANGED = [
    # «she refuses to pay until you fix the invoice»: משפט 26.12 §23 ⇒ DISPUTE (tests/test_mgr1038_legal_s23_s24.py)
    ("היא מסרבת לשלם יותר מ-500", Intent.UNKNOWN),
    ("she still refuses to pay?", Intent.UNKNOWN),
    ("he no longer refuses to pay", Intent.UNKNOWN),
    ("she never refuses to pay anything", Intent.UNKNOWN),
    ("she refuses to pay but I will", Intent.UNKNOWN),
    ("she refuses to pay for parking", Intent.UNKNOWN),
    ("he refuses to pay cash", Intent.UNKNOWN),
    ("הוא מסרב לשלם במזומן", Intent.UNKNOWN),
    ("she refuses to pay because she is in hospital", Intent.CANT_PAY),
    ("היא מסרבת לשלם כי היא בבית חולים", Intent.CANT_PAY),
    ("he refuses to pay because he already paid", Intent.PAID_CLAIM),
    ("הוא מסרב לשלם כי הוא כבר שילם", Intent.PAID_CLAIM),
    ("she refuses to pay because her lawyer said so", Intent.LEGAL),
    ("היא מסרבת לשלם אבל אני אשלם מחר", Intent.PROMISE),
    ("she refuses to pay because she will pay only if you fix it", Intent.PROMISE),
]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", REFUSALS)
def test_refusal_with_adverb_or_tail_is_dispute_with_pause_and_card(text):
    d = _d(text)
    assert d.intent is Intent.DISPUTE, (d.intent, d.tags)
    assert d.stop is Stop.PAUSE
    assert not d.auto_send
    assert THIRD_REFUSAL_TAG_1008 in d.tags
    assert text.strip()[:20] in (d.owner_summary or "")   # הציטוט המקורי, לא הצורה הקנונית
    assert "she won't pay" not in (d.owner_summary or "") and '"לא אשלם"' not in (d.owner_summary or "")


@pytest.mark.parametrize("text,intent", UNCHANGED)
def test_unchanged(text, intent):
    d = _d(text)
    assert d.intent is intent, (d.intent, d.tags)
    assert THIRD_REFUSAL_TAG_1008 not in d.tags


def test_same_decision_as_plain_refusal():
    a, b = _d("he still refuses to pay"), _d("he refuses to pay")
    def key(d):
        return (d.intent, d.stop, d.next_state, d.escalate, d.auto_send)
    assert key(a) == key(b)
