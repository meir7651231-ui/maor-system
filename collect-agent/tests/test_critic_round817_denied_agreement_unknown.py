"""מבקר 817 · FFFFFFFFFFFFFFFFFFFFFF 🟠: הכחשת ההסכמה / החוב ⇒ UNKNOWN (בלי השהיה, התזכורות ממשיכות).

«I never agreed to pay this» / «I never said I owe you anything» / «לא הסכמתי לשלם על זה» / «לא אמרתי שאני חייבת לכם»
⇒ UNKNOWN — הלקוח/ה חולק/ת על עצם החוב, אבל הבעלים לא מקבל/ת התרעה והגבייה ממשיכה. «I never agreed to this» /
«I never ordered this» ⇒ DISPUTE (תקין) — ההבדל הוא רק «to pay» / «owe». קיים לפני a918a26a (מנהל 998).
בקרות: «I never agreed to this» / «I never ordered this» ⇒ DISPUTE;
«I never said I won't pay. I'll pay tomorrow» ⇒ PROMISE.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

DENY = ["I never agreed to pay this", "I never said I owe you anything", "לא הסכמתי לשלם על זה"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="FFFFFFFFFFFFFFFFFFFFFF: «I never agreed to pay this» ⇒ UNKNOWN")
@pytest.mark.parametrize("text", DENY)
def test_denied_agreement_is_dispute(text):
    d = _d(text)
    assert d.intent is Intent.DISPUTE, (d.intent, d.tags)


@pytest.mark.parametrize("text", ["I never agreed to this", "I never ordered this"])
def test_control_dispute(text):
    assert _d(text).intent is Intent.DISPUTE


def test_control_negated_refusal_promise():
    assert _d("I never said I won't pay. I'll pay tomorrow").intent is Intent.PROMISE
