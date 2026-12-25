"""מבקר 816 · EEEEEEEEEEEEEEEEEEEEEE 🟠: שלילת-סירוב ⇒ 🔴 DISPUTE «חולק/ת על החוב» (התרעת-שווא).

«I'd never refuse to pay, just give me a week» / «I would never refuse to pay you» / «I never said I won't pay, give
me until Friday» / «I'm not saying I won't pay» / «לא אמרתי שלא אשלם, תן לי עד יום שישי» ⇒ DISPUTE — הלקוח/ה
מצהיר/ה במפורש שאינו/ה מסרב/ת, ומבקש/ת זמן; צריך PLAN_REQUEST/PROMISE/CANT_PAY, לא מחלוקת.
קיים לפני 530bbd47 (מנהל 996). בקרות: «I refuse to pay» / «I will never pay» / «לא אשלם בכלל» ⇒ DISPUTE.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

NEG = ["I'd never refuse to pay, just give me a week", "I would never refuse to pay you",
       "I never said I won't pay, give me until Friday", "לא אמרתי שלא אשלם, תן לי עד יום שישי"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="EEEEEEEEEEEEEEEEEEEEEE: «I'd never refuse to pay» ⇒ DISPUTE")
@pytest.mark.parametrize("text", NEG)
def test_negated_refusal_not_dispute(text):
    d = _d(text)
    assert d.intent is not Intent.DISPUTE, (d.intent, d.tags)


@pytest.mark.parametrize("text", ["I refuse to pay", "I will never pay", "לא אשלם בכלל"])
def test_control_dispute(text):
    assert _d(text).intent is Intent.DISPUTE
