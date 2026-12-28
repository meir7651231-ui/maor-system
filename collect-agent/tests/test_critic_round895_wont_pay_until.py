"""מבקר 895 · hhhhhhhhhhhhhhhhhhhhhhhh 🟠: «לא אשלם עד שתשלחו חשבונית» ⇒ DISPUTE «חולק/ת על החוב» — במקום תנאי.

תיקונים 887/889/891: «קודם תשלחו חשבונית ואז אשלם» / «אם תתקשרו אליי אשלם» ⇒ conditional_promise (תקין). אבל אותו
תנאי בשלילה: «לא אשלם עד שתתקשרו אליי» / «לא אשלם עד שתשלחו חשבונית» / «I won't pay until you send the invoice» /
«I will not pay until you call me» ⇒ DISPUTE «🔴 חולק/ת על החוב» — הלקוח לא חולק על החוב, הוא מתנה את התשלום
בפעולה של העסק; הבעלים רואה מחלוקת אדומה במקום «שלחו חשבונית / התקשרו».
בקרות: «קודם תשלחו חשבונית ואז אשלם» ⇒ conditional; «אם תתקשרו אליי אשלם» ⇒ conditional.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

CASES = ["לא אשלם עד שתתקשרו אליי", "לא אשלם עד שתשלחו חשבונית", "I won't pay until you send the invoice",
         "I will not pay until you call me"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _ok(d):
    return any(t.startswith("conditional") for t in d.tags) or d.intent in (Intent.COPY_REQUEST, Intent.CALLBACK)


@pytest.mark.xfail(strict=True, reason="hhhhhhhhhhhhhhhhhhhhhhhh: «לא אשלם עד שתשלחו חשבונית» ⇒ DISPUTE")
@pytest.mark.parametrize("text", CASES)
def test_wont_pay_until(text):
    d = _d(text)
    assert _ok(d), (d.intent, d.tags)


@pytest.mark.parametrize("text", ["קודם תשלחו חשבונית ואז אשלם", "אם תתקשרו אליי אשלם"])
def test_control(text):
    assert _ok(_d(text))
