"""מנהל 1034 (מבקר 846 🟠): הבטחה שמזכירה תשלום קודם להשוואה אינה טענת תשלום.

«אשלם מחר כמו ששילמתי בפעם הקודמת» ⇒ היה PAID_CLAIM על כל ה-1,200 ₪ בלי מועד. עכשיו PROMISE עם המועד, תג
`promise_like_before`, ובכרטיס ההודעה המקורית + הערה שהסכום לא נאמר. המסגרת סגורה: הפסוקית בסוף ההודעה, בלי «?»,
ומה שלפניה חייב להיקרא לבדו כהבטחה.
"""
from datetime import date

import pytest

from app.conversation import PROMISE_LIKE_BEFORE_TAG_1034, Intent, respond
from evals.harness import build_ctx

TOMORROW = date(2026, 11, 9)


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text,when", [
    ("אשלם מחר כמו ששילמתי בפעם הקודמת", TOMORROW),
    ("אשלם מחר, כמו ששילמתי בפעם שעברה.", TOMORROW),
    ("אשלם מחר כפי ששילמתי תמיד", TOMORROW),
    ("אשלם מחר את מה ששילמתי בחודש שעבר", TOMORROW),
    ("אשלם ביום חמישי, בדיוק כמו ששילמתי תמיד", date(2026, 11, 12)),
    ("נשלם מחר כמו ששילמנו בחודש הקודם", TOMORROW),
    ("I'll pay tomorrow like I paid last time", TOMORROW),
    ("I'll pay tomorrow, just like I paid before.", TOMORROW),
    ("We will pay on Friday, same as we paid last month.", date(2026, 11, 13)),
    ("אשלם כמו ששילמתי בחודש שעבר", None),
    ("אשלם כפול ממה ששילמתי בחודש שעבר", None),
    ("אשלם יותר ממה ששילמתי בחודש שעבר", None),
    ("I'll pay what I paid last month", None),
    ("I'll pay double what I paid last time", None),
])
def test_promise_not_paid_claim(text, when):
    d = _d(text)
    assert d.intent == Intent.PROMISE, (d.intent, d.owner_summary[:80])
    assert d.promise_date == when
    assert PROMISE_LIKE_BEFORE_TAG_1034 in d.tags
    assert "טוען/ת ששילם/ה" not in d.owner_summary
    assert "זו לא טענה ששולם" in d.owner_summary
    assert text[:40] in d.owner_summary          # ההודעה המקורית בכרטיס, לא הקטע שנקרא


def test_amount_in_promise_is_kept():
    d = _d("אשלם 500 מחר כמו ששילמתי בחודש שעבר")
    assert d.intent == Intent.PROMISE and d.promise_date == TOMORROW
    assert d.promised_agorot == 50000 and "partial_promise" in d.tags


@pytest.mark.parametrize("text", [
    "שילמתי כמו ששילמתי בחודש שעבר",              # טענת תשלום אמיתית
    "I paid like I paid last time",
    "שילמתי בחודש שעבר",
    "כמו ששילמתי בחודש שעבר",                     # אין הבטחה לפני הפסוקית
    "אשלם מחר כמו ששילמתי בפעם הקודמת?",          # שאלה
    "אשלם מחר כמו ששילמתי את החצי",               # הפסוקית ממשיכה — טענת חלק + הבטחה ליתרה (מסלול קיים)
])
def test_unchanged_paid_claim(text):
    d = _d(text)
    assert d.intent == Intent.PAID_CLAIM
    assert PROMISE_LIKE_BEFORE_TAG_1034 not in d.tags


@pytest.mark.parametrize("text,intent", [
    ("לא אשלם כמו ששילמתי בפעם הקודמת", Intent.DISPUTE),
    ("אשלם מחר את מה שלא שילמתי", Intent.PROMISE),
    ("אשלם מחר", Intent.PROMISE),
])
def test_unchanged_other(text, intent):
    d = _d(text)
    assert d.intent == intent
    assert PROMISE_LIKE_BEFORE_TAG_1034 not in d.tags
