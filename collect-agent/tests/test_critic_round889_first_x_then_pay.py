"""מבקר 889 · bbbbbbbbbbbbbbbbbbbbbbbb 🟠: «קודם תתקשרו אליי ואז אשלם» ⇒ הבטחה רגילה, התנאי נבלע.

תיקון 887 (5a9b2daf): «קודם תשלחו חשבונית ואז אשלם» / «send me the invoice and then I will pay» ⇒ conditional_promise
(תקין); «קודם תורידו את הקנס ואז אשלם» ⇒ conditional_discount (תקין). אבל תנאי אחר שהלקוח מציב לעסק: «קודם תתקשרו
אליי ואז אשלם» / «קודם תסבירו לי על מה החיוב ואז אשלם» / «first call me, then I will pay» / «first remove the late
fee, then I will pay» ⇒ PROMISE רגיל «אמר/ה שישלם (בלי תאריך). שאלתי עד מתי» — הדרישה לעסק לא מוצגת לבעלים.
בקרות: «קודם תשלחו חשבונית ואז אשלם» ⇒ conditional_promise; «קודם תורידו את הקנס ואז אשלם» ⇒ conditional_discount.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

CASES = ["קודם תתקשרו אליי ואז אשלם", "קודם תסבירו לי על מה החיוב ואז אשלם", "first call me, then I will pay",
         "first remove the late fee, then I will pay"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _cond(d):
    return any(t.startswith("conditional") for t in d.tags)


@pytest.mark.xfail(strict=True, reason="bbbbbbbbbbbbbbbbbbbbbbbb: «קודם תתקשרו אליי ואז אשלם» ⇒ PROMISE בלי תנאי")
@pytest.mark.parametrize("text", CASES)
def test_first_x_then_pay(text):
    d = _d(text)
    assert _cond(d), (d.intent, d.tags)


@pytest.mark.parametrize("text", ["קודם תשלחו חשבונית ואז אשלם", "קודם תורידו את הקנס ואז אשלם"])
def test_control(text):
    assert _cond(_d(text))
