"""מבקר 892 · eeeeeeeeeeeeeeeeeeeeeeee 🟠: תנאי-לעסק + מועד («אם תתקשרו אליי אשלם מחר») ⇒ «התחייב/ה» בלי תנאי.

תיקונים 889/891: «אם תתקשרו אליי אשלם» / «קודם תתקשרו אליי ואז אשלם» ⇒ conditional_promise (תקין); «אשלם מחר בתנאי
שתשלחו חשבונית» / «I will pay tomorrow once you send the invoice» ⇒ conditional_promise עם המועד (תקין). אבל כשנוסף
מועד לתבניות אחרות: «אם תתקשרו אליי אשלם מחר» / «קודם תתקשרו אליי ואז אשלם מחר» / «קודם תשלחו חשבונית ואז אשלם
מחר» / «I will pay tomorrow if you call me» ⇒ PROMISE «התחייב/ה לשלם עד יום שני 9.11» — התנאי נעלם, והבעלים רואה
התחייבות מלאה שהלקוח לא נתן.
בקרות: «אשלם מחר בתנאי שתשלחו חשבונית» ⇒ conditional; «I will pay tomorrow once you send the invoice» ⇒ conditional.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

CASES = ["אם תתקשרו אליי אשלם מחר", "קודם תתקשרו אליי ואז אשלם מחר", "קודם תשלחו חשבונית ואז אשלם מחר",
         "I will pay tomorrow if you call me"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _cond(d):
    return any(t.startswith("conditional") for t in d.tags)


@pytest.mark.xfail(strict=True, reason="eeeeeeeeeeeeeeeeeeeeeeee: «אם תתקשרו אליי אשלם מחר» ⇒ התנאי נעלם")
@pytest.mark.parametrize("text", CASES)
def test_conditional_with_date(text):
    d = _d(text)
    assert _cond(d), (d.intent, d.tags, d.promise_date)


@pytest.mark.parametrize("text", ["אשלם מחר בתנאי שתשלחו חשבונית", "I will pay tomorrow once you send the invoice"])
def test_control(text):
    assert _cond(_d(text))
