"""מבקר 776 · QQQQQQQQQQQQQQQQQQQQ 🟡: «נשארו 2 תשלומים» (דיווח על הסדר קיים) ⇒ PLAN_REQUEST + טיוטת פריסה חדשה.

«נשארו 2 תשלומים», «נשארו לי עוד 2 תשלומים», «נשארו 3 תשלומים לסיום», «only 2 payments left»,
«I have 2 installments left»
⇒ PLAN_REQUEST + PAUSE וטיוטה «בשמחה. הצעה לפריסת 1,200 ₪ בלי תוספת: 600 ₪ ב-15.11, …» — הלקוח/ה מדווח/ת על הסדר
**קיים** (כלומר חלק כבר שולם), לא מבקש/ת פריסה חדשה; לבעלים «ביקש/ה פריסה ל-2 תשלומים» במקום סימון ספירת-תשלומים
(כמו «I paid the first installment» ⇒ installment_count_claim; 691 כיסה רק «I paid, 2 installments left»).
בקרות: «I can do 200 a month» / «אפשר לפרוס ל-3 תשלומים?» ⇒ PLAN_REQUEST.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

LEFT = ["נשארו 2 תשלומים", "נשארו לי עוד 2 תשלומים", "נשארו 3 תשלומים לסיום", "only 2 payments left",
        "I have 2 installments left"]
CONTROLS = ["I can do 200 a month", "אפשר לפרוס ל-3 תשלומים?"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="QQQQQQQQQQQQQQQQQQQQ: «נשארו 2 תשלומים» ⇒ PLAN_REQUEST + פריסה חדשה")
@pytest.mark.parametrize("text", LEFT)
def test_installments_left_not_new_plan(text):
    d = _d(text)
    assert d.intent is not Intent.PLAN_REQUEST or "installment_count_claim" in d.tags, (d.intent, d.tags)


@pytest.mark.parametrize("text", CONTROLS)
def test_control_plan_request(text):
    assert _d(text).intent is Intent.PLAN_REQUEST
