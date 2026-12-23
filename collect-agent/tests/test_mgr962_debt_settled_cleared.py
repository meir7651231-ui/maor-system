"""מנהל 962 · מבקר 782: «החוב סגור / הוסדר» ⇒ טענת תשלום + השהיה (היה UNKNOWN — התזכורות המשיכו).

הכלל שמרני: שלילה, תנאי, עתיד או שאלה באותה הודעה ⇒ לא טענת תשלום מכוח הכלל הזה.
"""
import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx

PAID = [
    "I cleared the balance", "the balance is cleared", "it's settled", "it's all settled",
    "the debt has been cleared", "We've already cleared the invoice.", "we cleared it yesterday",
    "Hi, the balance is cleared, thanks",
    "החוב סגור", "החוב נסגר", "החוב שלי כבר הוסדר", "החוב סולק", "שלום, החוב סגור תודה",
    "הסדרתי את זה", "הסדרתי את החוב אתמול", "סילקנו את החוב",
]
NOT_PAID = [
    "is it settled?", "once it's settled I'll let you know", "the balance is not cleared", "it isn't settled",
    "I'll get it settled", "it will be settled tomorrow", "I want it settled", "I cleared my schedule",
    "that's settled then", "החוב לא סגור", "החוב סגור?", "האם החוב סגור", "כשהחוב ייסגר אודיע",
    "החשבון נסגר", "העניין סגור",
]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", PAID)
def test_settled_cleared_is_paid_claim_and_pauses(text):
    d = _d(text)
    assert d.intent is Intent.PAID_CLAIM, (text, d.intent)
    assert d.stop is Stop.PAUSE, (text, d.stop)


@pytest.mark.parametrize("text", NOT_PAID)
def test_negated_conditional_future_or_question_is_not_paid_claim(text):
    assert _d(text).intent is not Intent.PAID_CLAIM, text


def test_dispute_still_wins_over_settled():
    assert _d("it's settled as far as I'm concerned, I'm not paying").intent is not Intent.PAID_CLAIM
