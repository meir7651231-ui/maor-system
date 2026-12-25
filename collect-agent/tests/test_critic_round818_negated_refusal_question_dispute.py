"""מבקר 818 · GGGGGGGGGGGGGGGGGGGGGG 🟠: הכחשת-סירוב + שאלה על מועד ⇒ 🔴 DISPUTE (התרעת-שווא).

998/999 תיקנו «I never said I won't pay, give me until Friday» / «…, I'll pay Friday» ⇒ PROMISE 13.11. אבל כשהמועד
מנוסח כשאלה — «I never said I won't pay, is Friday ok?» / «…, can I pay Friday?» / «never said i won't pay, friday ok?»
או ההכחשה רטורית — «who said I won't pay? I'll pay Friday» — ⇒ DISPUTE «חולק/ת על החוב». קיים לפני 28d425b9 (מנהל 999).
בקרות: «I never said I won't pay, I'll pay Friday» ⇒ PROMISE 13.11; «can I pay Friday?» לא DISPUTE.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

CASES = ["I never said I won't pay, is Friday ok?", "I never said I won't pay, can I pay Friday?",
         "never said i won't pay, friday ok?", "who said I won't pay? I'll pay Friday"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="GGGGGGGGGGGGGGGGGGGGGG: «I never said I won't pay, is Friday ok?» ⇒ DISPUTE")
@pytest.mark.parametrize("text", CASES)
def test_negated_refusal_question_not_dispute(text):
    d = _d(text)
    assert d.intent is not Intent.DISPUTE, (d.intent, d.tags)


def test_control_promise():
    assert str(_d("I never said I won't pay, I'll pay Friday").promise_date) == "2026-11-13"


def test_control_question_not_dispute():
    assert _d("can I pay Friday?").intent is not Intent.DISPUTE
