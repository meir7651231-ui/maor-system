"""מבקר 814 · CCCCCCCCCCCCCCCCCCCCCC 🟠: סירוב באנגלית עם «never» / «no way» ⇒ UNKNOWN (בלי השהיה, התזכורות ממשיכות).

«I will never pay» / «I'll never pay this» / «I'm never paying this» / «I won't ever pay» / «no way I'm paying» /
«you will never get a penny from me» ⇒ UNKNOWN — הבעלים לא מקבל/ת התרעת מחלוקת והגבייה ממשיכה מול מי שסירב/ה.
בעברית המקבילות תקינות: «לעולם לא אשלם לכם» / «אף פעם לא אשלם» / «אין סיכוי שאשלם» ⇒ DISPUTE.
בקרות: «I refuse to pay» / «I am not paying» / «I won't pay» ⇒ DISPUTE; «I'll never forget your help» לא DISPUTE.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

NEVER = ["I will never pay", "I'll never pay this", "I'm never paying this", "I won't ever pay", "no way I'm paying"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="CCCCCCCCCCCCCCCCCCCCCC: «I will never pay» ⇒ UNKNOWN")
@pytest.mark.parametrize("text", NEVER)
def test_en_never_pay_is_dispute(text):
    d = _d(text)
    assert d.intent is Intent.DISPUTE, (d.intent, d.tags)


@pytest.mark.parametrize("text", ["I refuse to pay", "I am not paying", "I won't pay", "לעולם לא אשלם לכם",
                                  "אין סיכוי שאשלם"])
def test_control_dispute(text):
    assert _d(text).intent is Intent.DISPUTE


def test_control_never_forget_not_dispute():
    assert _d("I'll never forget your help").intent is not Intent.DISPUTE
