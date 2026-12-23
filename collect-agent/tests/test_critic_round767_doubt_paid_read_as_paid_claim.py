"""מבקר 767 · HHHHHHHHHHHHHHHHHHHH 🔴 (שארית 765/02d3783e): ספק/שלילה על הפועל המשני ⇒ PAID_CLAIM «טוען/ת ששילם/ה».

02d3783e סגר «סליחה שלא שילמתי» (ש+לא). אבל השלילה/הספק יושבים על הפועל הראשי: «I don't think I paid»,
«I'm not sure I paid», «I doubt I paid», «אני לא חושבת ששילמתי» ⇒ PAID_CLAIM: לבעלים «דנה כהן טוען/ת ששילם/ה 1,200 ₪.
התזכורות הושהו עד שתבדקו» — הלקוח/ה אומר/ת שכנראה **לא** שילם/ה. בעל העסק מחפש תשלום שלא קיים, והתזכורות נעצרות.
בקרות: «לא בטוחה ששילמתי» / «I'm not sure if I paid» / «I don't remember if I paid» ⇒ לא PAID_CLAIM;
«אני חושבת ששילמתי» / «I think I paid» ⇒ PAID_CLAIM (ספק חיובי — סביר).
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

DOUBT = ["I don't think I paid", "I'm not sure I paid", "I doubt I paid", "אני לא חושבת ששילמתי"]
NOT_CLAIM = ["לא בטוחה ששילמתי", "I'm not sure if I paid", "I don't remember if I paid"]
CLAIM = ["אני חושבת ששילמתי", "I think I paid"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="HHHHHHHHHHHHHHHHHHHH: «I don't think I paid» ⇒ PAID_CLAIM «טוען/ת ששילם/ה»")
@pytest.mark.parametrize("text", DOUBT)
def test_doubt_not_paid_claim(text):
    d = _d(text)
    assert d.intent is not Intent.PAID_CLAIM, (d.intent, d.owner_summary)


@pytest.mark.parametrize("text", NOT_CLAIM)
def test_control_unsure_not_claim(text):
    assert _d(text).intent is not Intent.PAID_CLAIM


@pytest.mark.parametrize("text", CLAIM)
def test_control_positive_belief_claim(text):
    assert _d(text).intent is Intent.PAID_CLAIM
