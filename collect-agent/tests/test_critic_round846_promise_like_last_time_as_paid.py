"""מבקר 846 · JJJJJJJJJJJJJJJJJJJJJJJ 🟠: הבטחה שמזכירה תשלום קודם («כמו ששילמתי») ⇒ PAID_CLAIM על כל ה-1,200 ₪.

«אשלם מחר כמו ששילמתי בפעם הקודמת» / «אשלם כמו ששילמתי בחודש שעבר» / «I'll pay tomorrow like I paid last time» /
«I'll pay what I paid last month» ⇒ PAID_CLAIM — לבעלים «טוען/ת ששילם/ה 1,200 ₪.
התזכורות הושהו עד שתבדקו»: הבטחה לעתיד הופכת לטענת-תשלום מלאה שלא נאמרה, והמועד (מחר) אובד. מנגד «אשלם מחר את מה שלא
שילמתי» / «אשלם מחר כי עוד לא שילמתי» ⇒ PROMISE 9.11 (תקין). וגם «אשלם בתשלום כפול» ⇒ 🔴 DISPUTE.
בקרות: «אשלם מחר את מה שלא שילמתי» ⇒ PROMISE; «שילמתי בחודש שעבר» ⇒ PAID_CLAIM.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

CASES = ["אשלם מחר כמו ששילמתי בפעם הקודמת", "אשלם כמו ששילמתי בחודש שעבר",
         "I'll pay tomorrow like I paid last time", "I'll pay what I paid last month"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="JJJJJJJJJJJJJJJJJJJJJJJ: «אשלם מחר כמו ששילמתי» ⇒ PAID_CLAIM 1,200")
@pytest.mark.parametrize("text", CASES)
def test_promise_mentioning_past_payment(text):
    d = _d(text)
    assert d.intent == Intent.PROMISE, (d.intent, d.owner_summary[:80])


def test_control_promise():
    assert _d("אשלם מחר את מה שלא שילמתי").intent == Intent.PROMISE


def test_control_paid():
    assert _d("שילמתי בחודש שעבר").intent == Intent.PAID_CLAIM
