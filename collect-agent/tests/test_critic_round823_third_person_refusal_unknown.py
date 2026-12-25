"""מבקר 823 · LLLLLLLLLLLLLLLLLLLLLL 🟠: סירוב בגוף שלישי («she refuses to pay» / «היא מסרבת לשלם») ⇒ UNKNOWN.

קרוב/ה שמדווח/ת שהחייב/ת מסרב/ת: «She refuses to pay» / «my husband refuses to pay» / «she will never pay» /
«היא מסרבת לשלם» / «בעלי מסרב לשלם» / «היא לא תשלם» ⇒ UNKNOWN — בלי השהיה ובלי התרעת-מחלוקת, התזכורות ממשיכות.
בגוף ראשון זה תקין («I refuse to pay» / «לא אשלם בכלל» ⇒ DISPUTE), וגם «she won't pay» / «he says he won't pay»
⇒ DISPUTE. קיים לפני ab5c72fa (מנהל 1005). בקרות: «she won't pay» / «I refuse to pay» ⇒ DISPUTE.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

CASES = ["She refuses to pay", "my husband refuses to pay", "היא מסרבת לשלם", "בעלי מסרב לשלם"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="LLLLLLLLLLLLLLLLLLLLLL: «She refuses to pay» ⇒ UNKNOWN")
@pytest.mark.parametrize("text", CASES)
def test_third_person_refusal_is_dispute(text):
    d = _d(text)
    assert d.intent is Intent.DISPUTE, (d.intent, d.tags)


@pytest.mark.parametrize("text", ["she won't pay", "I refuse to pay"])
def test_control_dispute(text):
    assert _d(text).intent is Intent.DISPUTE
