"""מנהל 1112 (מבקר 910 · wwwwwwwwwwwwwwwwwwwwwwww 🟠): תשלום חלקי + סירוב ליתרה ⇒ המחלוקת נשארת, והתשלום החלקי מתועד.

לפני: «כבר שילמתי 500, לא אשלם את השאר» ⇒ «🔴 חולק/ת על החוב» בלי `partial`, בלי הסכום — בעל העסק לא ידע שנטען תשלום
של 500 ₪ שצריך לבדוק ולקזז. אחרי: אותה מחלוקת (דחוף, השהיה, אותה טיוטה) + `partial` + הסכום שנטען + שורה בכרטיס +
פעולת «לבדוק בבנק/בסליקה».
"""
import pytest

from app.conversation import Escalation, Intent, Stop, respond
from evals.harness import build_ctx

PARTIAL = [
    ("כבר שילמתי 500, לא אשלם את השאר", 50000),
    ("I already paid 500, I won't pay the rest", 50000),
    ("I already paid 500 and I won't pay the rest", 50000),
    ("שילמתי 500 ולא אשלם יותר", 50000),
    ("לא אשלם עוד, כבר שילמתי חצי", None),
    ("I won't pay more, I already paid half", None),
    ("I won't pay, I already paid half", None),
    ("לא אשלם, שילמתי חצי", None),
]
UNTOUCHED = [
    # «…, the invoice is wrong» עבר ל-1114 (מבקר 911): נימוק אחרי הסירוב כבר לא מוחק את התשלום החלקי.
    ("I won't pay the rest", Intent.DISPUTE),
    ("לא אשלם את השאר", Intent.DISPUTE),
    ("I already paid, I won't pay the late fee", Intent.DISPUTE),
    ("I won't pay, you charged me twice", Intent.DISPUTE),
    ("I won't pay the rest, I already paid 500. stop texting me", Intent.OPT_OUT),
    ("I won't pay, I already paid", Intent.PAID_CLAIM),           # 1110: טענת-תשלום מלאה
]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text,paid", PARTIAL)
def test_dispute_stays_and_carries_the_partial_payment(text, paid):
    d, bare = _d(text), _d("לא אשלם את השאר")
    assert d.intent is Intent.DISPUTE and d.secondary == (Intent.PAID_CLAIM,)
    assert (d.stop, d.escalate, d.auto_send) == (Stop.PAUSE, Escalation.URGENT, False)
    assert d.reply == bare.reply                                   # הטיוטה ללקוח/ה לא משתנה — עדיין מחלוקת
    assert "partial" in d.tags and d.paid_agorot == paid
    assert "חולק/ת על החוב" in d.owner_summary and "ששילם/ה חלק" in d.owner_summary
    assert ("(500 ₪)" in d.owner_summary) is (paid is not None)
    assert "לבדוק בבנק/בסליקה ולסמן בחשבונית ירוקה" in d.owner_actions
    assert len(d.owner_actions) == len(set(d.owner_actions))


@pytest.mark.parametrize("text,intent", UNTOUCHED)
def test_untouched(text, intent):
    d = _d(text)
    assert d.intent is intent and "partial" not in d.tags and d.paid_agorot is None
    # מנהל 1113: בהסרה ההחלטה לא משתנה, אבל הכרטיס כן אומר שנטען תשלום חלקי (שארית 1112 א נסגרה).
    assert ("ששילם/ה חלק" in (d.owner_summary or "")) is (intent is Intent.OPT_OUT)
