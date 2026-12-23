"""מנהל 950 · מבקר 771 (LLLLLLLLLLLLLLLLLLLL 🟠): הבטחת מסירה פיזית של כסף / מזומן / צ׳ק = הבטחת תשלום.

היום ראשון 8.11. לפני: «אביא מזומן מחר», «אקפוץ אליכם מחר עם הכסף», «I'll drop off a check tomorrow» ⇒ UNKNOWN +
Stop.NONE — התזכורות המשיכו ולבעל העסק לא היה מועד. אחרי: PROMISE + השהיה, עם אותו מועד שהיה מתקבל מ«אשלם …».
ננעל גם מה שבמכוון לא השתנה: שלילה, גוף שלישי, שאלה, ומושא שאינו כסף («אשלח אישור תשלום»).
"""
from datetime import date

import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


DATED = [
    ("אביא מזומן מחר", date(2026, 11, 9)),
    ("אביא את הכסף ביום שלישי", date(2026, 11, 10)),
    ("נביא את התשלום ביום חמישי", date(2026, 11, 12)),
    ("אקפוץ אליכם מחר עם הכסף", date(2026, 11, 9)),
    ("אגיע ביום ראשון עם צ׳ק", date(2026, 11, 15)),
    ("אשלח לכם את התשלום מחר", date(2026, 11, 9)),
    ("I'll drop off a check tomorrow", date(2026, 11, 9)),
    ("I'll come by tomorrow with the money", date(2026, 11, 9)),
    ("I'll post a cheque tomorrow", date(2026, 11, 9)),
    ("I'll leave the money at reception on Monday", date(2026, 11, 9)),
]
UNDATED = ["אשאיר צ'ק בתיבת הדואר", "אשלח צ'ק בדואר השבוע", "אביא מזומן", "אביא את הכסף כשאקבל משכורת",
           "I'll mail a check this week", "I'll bring a check when I get paid"]
# (משפט מסירה, משפט «אשלם» מקביל) — חייבים לקבל אותה הכרעה
PAIRS = [("אביא מזומן מחר", "אשלם מחר"), ("אביא את הכסף ביום שלישי", "אשלם ביום שלישי"),
         ("אשלח צ'ק בדואר השבוע", "אשלם השבוע"), ("I'll mail a check this week", "I'll pay this week"),
         ("I'll drop off a check tomorrow", "I'll pay tomorrow")]
NOT_PROMISE = ["לא אביא מזומן מחר", "לא אביא שום כסף", "I won't drop off a check", "הוא יביא מזומן מחר",
               "אפשר להביא מזומן מחר?", "should I mail a check?", "אשלח אישור תשלום", "אשלח לכם צילום של הצ'ק",
               "כבר הבאתי מזומן"]


@pytest.mark.parametrize("text,when", DATED)
def test_delivery_promise_with_date(text, when):
    d = _d(text)
    assert d.intent is Intent.PROMISE, (d.intent, d.owner_summary)
    assert d.stop is Stop.PAUSE
    assert d.promise_date == when


@pytest.mark.parametrize("text", UNDATED)
def test_delivery_promise_without_date_pauses(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE, (d.intent, d.owner_summary)
    assert d.stop is Stop.PAUSE
    assert d.promise_date is None


@pytest.mark.parametrize("delivery,pay", PAIRS)
def test_same_decision_as_pay_verb(delivery, pay):
    a, b = _d(delivery), _d(pay)
    assert (a.intent, a.stop, a.promise_date, a.pause_until) == (b.intent, b.stop, b.promise_date, b.pause_until)


@pytest.mark.parametrize("text", NOT_PROMISE)
def test_not_a_promise(text):
    d = _d(text)
    assert d.intent is not Intent.PROMISE, (d.intent, d.owner_summary)
    assert d.promise_date is None
