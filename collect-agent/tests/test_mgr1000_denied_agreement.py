"""מנהל 1000 (מבקר 817 · FFFFFFFFFFFFFFFFFFFFFF · ⚖️ משפט 25.12 §14 🔴): הכחשת עצם ההתחייבות או הסכום — «I never agreed
to pay this», «לא הסכמתי לשלם על זה» — נקראה UNKNOWN + Stop.NONE (התזכורות המשיכו). עכשיו: מחלוקת + השהיה + כרטיס,
מענה ניטרלי בלי סכום ובלי קישור. הכחשת מועד / אופן בלבד — לא מחלוקת ולא הבטחה (הגבול של §14).
"""
import re

import pytest

from app.conversation import DENIED_AGREEMENT_TAG_1000, Intent, Stop, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", [
    "I never agreed to pay this", "I never agreed to pay", "I never agreed to pay that amount",
    "I never agreed to pay you anything", "I didn't agree to pay this", "I did not agree to pay for this",
    "I haven't agreed to pay that", "we never agreed to pay this much", "Look, I never agreed to pay this.",
    "I never said I owe you anything", "I never said I owe you",
    "לא הסכמתי לשלם על זה", "לא הסכמתי לשלם", "מעולם לא הסכמתי לשלם את זה", "אני מעולם לא הסכמתי לשלם על זה",
    "לא הסכמתי לסכום הזה", "לא הסכמתי לעסקה", "לא הסכמתי לחיוב הזה",
    "לא אמרתי שאני חייבת לכם", "אף פעם לא אמרתי שאני חייב לכם כסף",
])
def test_denied_agreement_is_dispute_and_pauses(text):
    d = _d(text)
    assert d.intent is Intent.DISPUTE, (d.intent, d.tags)
    assert d.stop is Stop.PAUSE and not d.auto_send
    assert DENIED_AGREEMENT_TAG_1000 in d.tags
    assert text[:20] in d.owner_summary   # הכרטיס מציג את ההודעה המקורית
    # §14: מענה ניטרלי — בלי סכום ובלי קישור תשלום
    assert not d.reply or not re.search(r"https?://|₪|\d{3,}", d.reply), d.reply


@pytest.mark.parametrize("text", [
    "I never agreed I'd pay next week", "I never agreed to pay by Friday", "I never agreed to pay tomorrow",
    "לא הסכמתי לשלם ביום שישי", "לא הסכמתי לשלם מחר",
])
def test_denying_only_a_date_is_neither_dispute_nor_promise(text):
    d = _d(text)
    assert d.intent is Intent.UNKNOWN, (d.intent, d.tags)
    assert DENIED_AGREEMENT_TAG_1000 not in d.tags


@pytest.mark.parametrize("text,intent", [
    ("I never agreed to pay this, I'll pay Friday", Intent.PROMISE),
    ("I never agreed to pay this, stop texting me", Intent.OPT_OUT),
    ("I never agreed to pay in installments", Intent.PLAN_REQUEST),
    ("did I agree to pay this?", Intent.UNKNOWN),
    ("I agreed to pay this", Intent.UNKNOWN),
    ("she never agreed to pay this", Intent.UNKNOWN),
    ("I never said I'd pay", Intent.UNKNOWN),
    ("I never agreed to pay this until it's fixed", Intent.UNKNOWN),
])
def test_not_touched(text, intent):
    d = _d(text)
    assert d.intent is intent, (d.intent, d.tags)
    assert DENIED_AGREEMENT_TAG_1000 not in d.tags


@pytest.mark.parametrize("text", ["I never agreed to this", "I never ordered this", "לא הזמנתי את זה",
                                  "I don't owe you anything", "לא הסכמנו לשלם על זה"])
def test_existing_disputes_keep_their_own_path(text):
    d = _d(text)
    assert d.intent is Intent.DISPUTE and DENIED_AGREEMENT_TAG_1000 not in d.tags
