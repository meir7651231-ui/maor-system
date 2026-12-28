"""מבקר 896 · iiiiiiiiiiiiiiiiiiiiiiii 🔴: «לא אשלם עד סוף החודש / עד שאקבל משכורת» ⇒ DISPUTE «🔴 חולק/ת על החוב».

תיקון 895 (8f0bb218): «לא אשלם עד שתשלחו חשבונית / שתתקשרו אליי» ⇒ conditional_promise (תקין); «לא אשלם עד שתוכיחו
שאני חייב» ⇒ DISPUTE (תקין); «אשלם רק אחרי שאקבל משכורת» ⇒ PROMISE vague (תקין). אבל דחייה עד מועד / אירוע של הלקוח:
«לא אשלם עד שאקבל משכורת» / «לא אשלם עד ה-10 לחודש» / «לא אשלם עד סוף החודש» / «I won't pay until I get paid» ⇒
DISPUTE — לקוח שמודה בחוב ומבקש לדחות מסומן כחולק על החוב, בלי מועד ובלי השהיה עד התאריך.
בקרות: «אשלם רק אחרי שאקבל משכורת» ⇒ לא DISPUTE; «לא אשלם עד שתוכיחו שאני חייב» ⇒ DISPUTE.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

CASES = ["לא אשלם עד שאקבל משכורת", "לא אשלם עד ה-10 לחודש", "לא אשלם עד סוף החודש", "I won't pay until I get paid"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="iiiiiiiiiiiiiiiiiiiiiiii: «לא אשלם עד סוף החודש» ⇒ DISPUTE")
@pytest.mark.parametrize("text", CASES)
def test_wont_pay_until_self(text):
    d = _d(text)
    assert d.intent != Intent.DISPUTE, (d.intent, d.tags)


def test_control_promise_after_salary():
    assert _d("אשלם רק אחרי שאקבל משכורת").intent != Intent.DISPUTE


def test_control_prove_is_dispute():
    assert _d("לא אשלם עד שתוכיחו שאני חייב").intent == Intent.DISPUTE
