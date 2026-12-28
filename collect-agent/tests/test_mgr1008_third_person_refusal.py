"""מנהל 1008 (מבקר 823 · LLLLLLLLLLLLLLLLLLLLLL 🟠): סירוב מפורש בגוף שלישי שהוא כל ההודעה ⇒ DISPUTE + השהיה + כרטיס.

היה: «She refuses to pay» / «היא מסרבת לשלם» / «בעלי מסרב לשלם» / «אני מסרבת לשלם» ⇒ UNKNOWN — בלי השהיה, התזכורות
ממשיכות, ובעל העסק לא מקבל התרעת מחלוקת. «she won't pay» / «I refuse to pay» כבר היו DISPUTE.
"""
import pytest

from app.conversation import THIRD_REFUSAL_TAG_1008, Intent, Stop, respond
from evals.harness import build_ctx

REFUSALS = [
    "She refuses to pay", "he refuses to pay", "my husband refuses to pay", "My wife refuses to pay this",
    "he refused to pay this invoice!", "my wife is refusing to pay you", "they're refusing to pay",
    "she simply refuses to pay.", "Hi, my husband refuses to pay the bill",
    "היא מסרבת לשלם", "הוא מסרב לשלם", "בעלי מסרב לשלם", "אשתי מסרבת לשלם את החשבונית.", "הם מסרבים לשלם",
    "היא סירבה לשלם לך", "היי, אשתי מסרבת לשלם", "אני מסרבת לשלם", "אני מסרב לשלם את זה", "אנחנו מסרבים לשלם",
    "היא פשוט מסרבת לשלם",
]

# (טקסט, הכוונה שהייתה לפני השינוי ונשארה)
UNCHANGED = [
    ("she never refuses to pay", Intent.UNKNOWN), ("היא לא מסרבת לשלם", Intent.UNKNOWN),
    ("she refuses to pay?", Intent.UNKNOWN), ("היא מסרבת לשלם?", Intent.UNKNOWN),
    ("היא מסרבת לשלם יותר מ-500", Intent.UNKNOWN),
    ("she refuses to pay, she's in hospital", Intent.CANT_PAY),
    # «she will never pay» / «היא לא תשלם» / «הוא לא ישלם» / «…until you fix the invoice»: משפט 26.12 §23 פתח את הנעילה
    # ⇒ DISPUTE + third_person_refusal, נעול ב-tests/test_mgr1038_legal_s23_s24.py
    ("She didn't refuse to pay", Intent.DISPUTE),
    ("she won't pay", Intent.DISPUTE), ("my wife won't pay", Intent.DISPUTE), ("I refuse to pay", Intent.DISPUTE),
    ("לא אשלם", Intent.DISPUTE),
]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", REFUSALS)
def test_third_person_refusal_is_dispute_with_pause_and_card(text):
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


def test_same_decision_as_wont_pay():
    a, b = _d("She refuses to pay"), _d("she won't pay")
    def key(d):
        return (d.intent, d.stop, d.next_state, d.escalate, d.auto_send)
    assert key(a) == key(b)
