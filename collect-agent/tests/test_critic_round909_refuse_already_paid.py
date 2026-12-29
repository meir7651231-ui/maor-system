"""מבקר 909 · vvvvvvvvvvvvvvvvvvvvvvvv 🔴: «לא אשלם, כבר שילמתי» / «I won't pay, I already paid» ⇒ DISPUTE.

«לא משלם שוב, כבר שילמתי» / «I already paid, not paying again» ⇒ PAID_CLAIM «טוען/ת ששילם/ה — הושהו עד שתבדקו»
(תקין). אבל סירוב + טענת-תשלום בסדר אחר או בלי «שוב»: «לא אשלם, כבר שילמתי» / «I won't pay, I already paid» /
«I'm not paying again, I already paid» / «כבר שילמתי, לא אשלם שוב» ⇒ DISPUTE «🔴 חולק/ת על החוב» — הכללה של 908 בלי
«אונליין»: הבעלים לא מתבקש לבדוק תשלום שהלקוח טוען שביצע.
בקרות: «לא משלם שוב, כבר שילמתי» / «I already paid, not paying again» ⇒ PAID_CLAIM.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

CASES = ["לא אשלם, כבר שילמתי", "I won't pay, I already paid", "I'm not paying again, I already paid",
         "כבר שילמתי, לא אשלם שוב"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="vvvvvvvvvvvvvvvvvvvvvvvv: «לא אשלם, כבר שילמתי» ⇒ DISPUTE")
@pytest.mark.parametrize("text", CASES)
def test_refuse_already_paid(text):
    d = _d(text)
    assert d.intent == Intent.PAID_CLAIM, (d.intent, d.tags)


@pytest.mark.parametrize("text", ["לא משלם שוב, כבר שילמתי", "I already paid, not paying again"])
def test_control(text):
    assert _d(text).intent == Intent.PAID_CLAIM
