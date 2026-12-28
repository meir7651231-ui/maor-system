"""מבקר 891 · dddddddddddddddddddddddd 🟠: «אם תתקשרו אליי אשלם» ⇒ הבטחה רגילה, התנאי נבלע.

תיקון 889 (d50b5b18): «קודם תתקשרו אליי ואז אשלם» / «first call me, then I will pay» / «קודם תסבירו לי על מה החיוב
ואז אשלם» ⇒ conditional_promise (תקין); «I will pay once you send the invoice» ⇒ conditional_promise (תקין). אבל
אותו תנאי בתבנית «אם / בתנאי / אחרי ש»: «אם תתקשרו אליי אשלם» / «אשלם אחרי שתתקשרו אליי» / «I will pay only if you
call me» / «I will pay after you explain the charge» ⇒ PROMISE רגיל «שאלתי עד מתי» — הדרישה לעסק לא מוצגת לבעלים.
בקרות: «קודם תתקשרו אליי ואז אשלם» ⇒ conditional_promise; «I will pay once you send the invoice» ⇒ conditional_promise.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

CASES = ["אם תתקשרו אליי אשלם", "אשלם אחרי שתתקשרו אליי", "I will pay only if you call me",
         "I will pay after you explain the charge"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _cond(d):
    return any(t.startswith("conditional") for t in d.tags)


@pytest.mark.xfail(strict=True, reason="dddddddddddddddddddddddd: «אם תתקשרו אליי אשלם» ⇒ PROMISE בלי תנאי")
@pytest.mark.parametrize("text", CASES)
def test_if_x_then_pay(text):
    d = _d(text)
    assert _cond(d), (d.intent, d.tags)


@pytest.mark.parametrize("text", ["קודם תתקשרו אליי ואז אשלם", "I will pay once you send the invoice"])
def test_control(text):
    assert _cond(_d(text))
