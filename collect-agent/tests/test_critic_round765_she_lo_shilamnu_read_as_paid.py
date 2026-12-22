"""מבקר 765 · FFFFFFFFFFFFFFFFFFFF 🔴: «סליחה שלא שילמנו» (ש+לא) ⇒ PAID_CLAIM «טוען/ת ששילם/ה 1,200 ₪».

שלילה שנצמדת ל-«ש» הזיקה לא נקראת: «סליחה שלא שילמתי», «מצטערת שלא שילמתי»,
«סליחה שלא שילמנו», «זה שלא שילמנו זה בגלל בעלי», «בעלי אחראי על זה שלא שילמנו»
⇒ PAID_CLAIM: לבעלים «דנה כהן טוען/ת ששילם/ה 1,200 ₪. התזכורות הושהו עד שתבדקו» + השהיה — ההפך הגמור ממה שנכתב
(הלקוח/ה **מודה** שלא שילם/ה). בעל העסק מחפש תשלום שלא קיים, והתזכורות נעצרות.
בקרות: «עוד לא שילמנו» / «לא שילמנו עדיין» / «סליחה שעוד לא שילמתי» ⇒ לא PAID_CLAIM; «שילמנו» ⇒ PAID_CLAIM.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

ADMITS_UNPAID = ["סליחה שלא שילמנו", "סליחה שלא שילמתי", "מצטערת שלא שילמתי", "חבל שלא שילמנו בזמן",
                 "זה שלא שילמנו זה בגלל בעלי", "בעלי אחראי על זה שלא שילמנו"]
CONTROLS_UNPAID = ["עוד לא שילמנו", "לא שילמנו עדיין", "סליחה שעוד לא שילמתי"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="FFFFFFFFFFFFFFFFFFFF: «סליחה שלא שילמנו» ⇒ PAID_CLAIM «טוען/ת ששילם/ה»")
@pytest.mark.parametrize("text", ADMITS_UNPAID)
def test_she_lo_not_paid_claim(text):
    d = _d(text)
    assert d.intent is not Intent.PAID_CLAIM, (d.intent, d.owner_summary)


@pytest.mark.parametrize("text", CONTROLS_UNPAID)
def test_control_unpaid_not_paid_claim(text):
    assert _d(text).intent is not Intent.PAID_CLAIM


def test_control_paid():
    assert _d("שילמנו").intent is Intent.PAID_CLAIM
