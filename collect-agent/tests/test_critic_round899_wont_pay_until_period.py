"""מבקר 899 · llllllllllllllllllllllll 🔴: «לא אשלם עד השבוע הבא / החודש הבא» ⇒ DISPUTE «🔴 חולק/ת על החוב».

תיקון 896 (efe9c437): «לא אשלם עד סוף החודש / עד שאקבל משכורת» / «I won't pay until tomorrow / before Friday» ⇒
PROMISE (תקין). אבל דחייה עד תקופה יחסית: «לא אשלם עד השבוע הבא» / «לא אשלם עד החודש הבא» / «I won't pay until next
week» / «I won't pay until the end of the month» (וגם «until next month») ⇒ DISPUTE — לקוח שמודה בחוב ומבקש לדחות
מסומן כחולק על החוב; התזכורות מושהות כמחלוקת, בלי מועד.
בקרות: «לא אשלם עד סוף החודש» / «I won't pay until tomorrow» ⇒ לא DISPUTE.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

CASES = ["לא אשלם עד השבוע הבא", "לא אשלם עד החודש הבא", "I won't pay until next week",
         "I won't pay until the end of the month"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="llllllllllllllllllllllll: «לא אשלם עד השבוע הבא» ⇒ DISPUTE")
@pytest.mark.parametrize("text", CASES)
def test_wont_pay_until_period(text):
    d = _d(text)
    assert d.intent != Intent.DISPUTE, (d.intent, d.tags)


@pytest.mark.parametrize("text", ["לא אשלם עד סוף החודש", "I won't pay until tomorrow"])
def test_control(text):
    assert _d(text).intent != Intent.DISPUTE
