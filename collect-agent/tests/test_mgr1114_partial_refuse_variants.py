"""מנהל 1114 (מבקר 911 · xxxxxxxxxxxxxxxxxxxxxxxx 🟠): וריאנטים של «שילמתי חלק, לא אשלם את השאר» שאיבדו את החלקי.

לפני: מושא לפני הפועל («שילמתי 500, את השאר לא אשלם»), נימוק אחרי הסירוב («…כי השירות היה גרוע»), וסכום במטבע אחר
(«I paid $500, I won't pay the rest») ⇒ «🔴 חולק/ת על החוב» בלי `partial` ובלי הסכום. אחרי: אותה מחלוקת (דחוף, השהיה,
אותה טיוטה) + `partial` + הסכום (בשקלים בלבד) + שורה בכרטיס + פעולת בדיקה.
"""
import pytest

from app.conversation import Escalation, Intent, Stop, respond
from evals.harness import build_ctx

CHECK = "לבדוק בבנק/בסליקה ולסמן בחשבונית ירוקה"
PARTIAL = [
    ("שילמתי 500, את השאר לא אשלם", 50000),
    ("שילמתי 500, את היתרה אני לא אשלם", 50000),
    ("I paid 500, the rest I won't pay", 50000),
    ("I paid 500, the balance I'm not paying", 50000),
    ("שילמתי 500 אבל לא אשלם את השאר כי השירות היה גרוע", 50000),
    ("I paid 500 but I won't pay the rest, the service was bad", 50000),
    ("I paid 500 but I won't pay the rest because the service was bad", 50000),
    ("I already paid 500, I won't pay the rest, the invoice is wrong", 50000),
    ("שילמתי חצי, את השאר לא אשלם", None),
]
UNTOUCHED = [
    "I paid 500, I won't pay the rest until you fix it",       # תנאי, לא נימוק
    "I paid 500, I won't pay the rest, until you fix it",
    "I paid $500, I won't pay",                                 # מטבע אחר בלי «השאר» ⇒ אין הצהרה שזה חלק
    "I already paid, I won't pay the rest",                     # אין טענת-תשלום חלקית
    "I already paid, I won't pay the late fee",
    "את השאר לא אשלם",
]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text,paid", PARTIAL)
def test_dispute_stays_and_carries_the_partial_payment(text, paid):
    d, bare = _d(text), _d("לא אשלם את השאר")
    assert d.intent is Intent.DISPUTE and d.secondary == (Intent.PAID_CLAIM,)
    assert (d.stop, d.escalate, d.auto_send) == (Stop.PAUSE, Escalation.URGENT, False)
    assert d.reply == bare.reply
    assert "partial" in d.tags and d.paid_agorot == paid
    assert d.owner_summary.count("ששילם/ה חלק") == 1 and ("(500 ₪)" in d.owner_summary) is (paid is not None)
    assert d.owner_actions.count(CHECK) == 1 and len(d.owner_actions) == len(set(d.owner_actions))


def test_foreign_currency_partial_has_no_shekel_amount():
    d = _d("I paid $500, I won't pay the rest")
    assert d.intent is Intent.DISPUTE and "partial" in d.tags and d.paid_agorot is None
    assert "לא בוצעה המרה" in d.owner_summary and "₪" not in d.owner_summary.split("התזכורות הושהו.")[1]
    assert CHECK in d.owner_actions


@pytest.mark.parametrize("text", UNTOUCHED)
def test_untouched(text):
    d = _d(text)
    assert d.intent is Intent.DISPUTE and "partial" not in d.tags and d.paid_agorot is None
    assert "ששילם/ה חלק" not in d.owner_summary


def test_rest_promised_is_not_a_dispute():
    d = _d("שילמתי 500, את השאר אשלם מחר")
    assert d.intent is Intent.PAID_CLAIM and "rest_promised" in d.tags
