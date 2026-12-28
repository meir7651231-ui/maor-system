"""מנהל 976 · QA42 (D) 🟠: הבטחה מותנית בפעולה של העסק ⇒ כרטיס עם התנאי, בלי אישור מועד.

היה: «אשלם מחר בתנאי שתתקנו את החשבונית», «I'll pay Friday only if you send a corrected invoice» ⇒ הבטחה רגילה —
«רשמנו שהתשלום צפוי…» + כרטיס «התחייב/ה עד …» בלי התנאי. עכשיו: PROMISE + `conditional_promise`, בלי promise_date,
השהיה עד הכרעת בעל העסק, והתנאי + המועד שנאמר מופיעים בסיכום לבעלים (כמו 593 להנחה).
ננעל שלא השתנה: הבטחה נקייה, תנאי שתלוי בלקוח, בקשת קישור / פרטי תשלום, בקשת קבלה בלי תנאי, תנאי-הנחה (593).
"""
import pytest

from app.conversation import Escalation, Intent, State, Stop, respond
from evals.harness import build_ctx

CONDITIONAL = [
    "אשלם מחר בתנאי שתתקנו את החשבונית",
    "אשלם מחר אם תשלחו חשבונית מתוקנת",
    "אם תתקנו את החשבונית אשלם מחר",
    "אשלם מחר אחרי שתשלחו לי קבלה",
    "אשלם ביום ראשון בתנאי שתסיימו את העבודה",
    "אשלם כשתשלחו לי את החשבונית",
    "I'll pay Friday only if you send a corrected invoice",
    "I'll pay tomorrow if you fix the invoice",
    "if you send a corrected invoice I'll pay Friday",
    "I'll pay on Friday provided you send me the invoice again",
    "I'll pay tomorrow as long as you correct the amount",
    "I'll pay Monday once you finish the job",
]

UNCHANGED_PLAIN_PROMISE = [
    "אשלם מחר",
    # הוצא במנהל 1060 (מבקר 868): «אשלם מחר אם יהיה לי כסף» — תנאי שתלוי באמצעי הלקוח/ה ⇒ hedged_promise, לא הבטחה
    # (נבדק ב-tests/test_mgr1060_hedged_promise_and_anchor_day.py)
    "אשלם מחר בתנאי שהמשכורת תיכנס",
    "אשלם מחר, תשלחו לי קבלה",
    "אשלם מחר, ואם תשלחו קבלה אשמח",
    "אשלם מחר אם תשלחו לי את הקישור",
    "אם תשלחו לי קישור אשלם היום",
    "אשלם מחר כשתשלחו את הפרטים",
    "I'll pay Friday, please send a receipt",
    "I'll pay tomorrow if you send me the link",
    "I'll pay tomorrow if you send me the bank details",
]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", CONDITIONAL)
def test_condition_on_business_action_goes_to_owner(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE
    assert "conditional_promise" in d.tags
    assert d.promise_date is None and d.requested_date is None
    assert d.stop is Stop.PAUSE and d.pause_until is None
    assert d.next_state is State.AWAITING_OWNER
    assert d.escalate is not Escalation.NONE
    assert not d.auto_send
    assert "בתנאי" in d.owner_summary
    assert any("התנה" in a for a in d.owner_actions)
    # התשובה ללקוח/ה לא מאשרת מועד
    assert d.reply and "צפוי" not in d.reply and "רשמנו" not in d.reply


@pytest.mark.parametrize("text", UNCHANGED_PLAIN_PROMISE)
def test_plain_promise_unchanged(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE
    assert "conditional_promise" not in d.tags
    assert d.promise_date is not None


def test_stated_date_and_condition_appear_on_card():
    d = _d("אשלם מחר בתנאי שתתקנו את החשבונית")
    plain = _d("אשלם מחר")
    assert plain.promise_date.strftime("%d/%m/%Y") in d.owner_summary
    assert "בתנאי שתתקנו את החשבונית" in d.owner_summary


def test_english_condition_quoted_on_card():
    d = _d("I'll pay Friday only if you send a corrected invoice")
    assert "only if you send a corrected invoice" in d.owner_summary
    assert "invoice_fix" in d.tags  # הפעולה «לתקן את החשבונית» נשארת


def test_discount_condition_stays_593():
    d = _d("אשלם מחר אם תורידו ל-1000")
    assert "conditional_discount" in d.tags and "conditional_promise" not in d.tags


def test_residual_amount_condition_tagged():
    # שארית 976 (א) — נסגרה במנהל 979 (היה xfail): נשאר מחלוקת, אבל התנאי מסומן בכרטיס
    assert "conditional_promise" in _d("אשלם ביום חמישי רק אם תתקנו את הסכום").tags
