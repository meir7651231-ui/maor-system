"""מנהל 870 (מבקר 655 ZZZZZZZZZZZZZZZ 🟠): «<אמצעי תשלום> לא עובד» שאינו ארנק / «…פיי» נקרא כמחלוקת על החוב.
חוב 1,200 ₪. לפני התיקון «כרטיס מקס לא עובד», «דיינרס לא עובד», «הוראת הקבע לא עובדת», «ההעברה הבנקאית לא עובדת»
⇒ DISPUTE: כרטיס «🔴 חולק/ת על החוב» + עצירת תזכורות, על לקוח שמנסה לשלם. עכשיו: אותו מסלול של 865 / 869 —
how_to_pay + payment_failed + כרטיס 💳, טיוטה לאישור (לא נשלחת לבד), בלי עצירת תזכורות.
ננעל גם מה שלא השתנה: טענה נגד החוב לצד התקלה ⇒ מחלוקת; «מקס לא עובד» (שם פרטי) / מוצר של העסק ⇒ מחלוקת.
"""
import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", [
    "כרטיס מקס לא עובד", "הכרטיס של מקס לא עובד", "כרטיס כאל שלי לא עובד", "כרטיס האשראי של ישראכרט לא עובד",
    "דיינרס לא עובד", "אמקס לא עובד לי", "אמריקן אקספרס לא עובד", "ויזה לא עוברת", "המסטרקארד לא עובד",
    "הוראת הקבע לא עובדת", "הוראת קבע לא עובדת", 'הו"ק לא עובדת',
    "ההעברה הבנקאית לא עובדת", "העברה בנקאית לא עוברת", "ההעברה הבנקאית אצלי לא עובדת",
])
def test_payment_means_failure_is_payment_failed(text):
    d = _d(text)
    assert d.intent is Intent.HOW_TO_PAY
    assert "payment_failed" in d.tags
    assert d.stop is Stop.NONE            # התזכורות לא נעצרות
    assert d.auto_send is False           # הטיוטה מחכה לאישור בעל העסק
    assert "💳" in d.owner_summary and "חולק/ת על החוב" not in d.owner_summary.split(chr(34))[0]


@pytest.mark.parametrize("text", [
    "כרטיס מקס לא עובד, אני לא משלם על זה", "הוראת הקבע לא עובדת, הסכום מוגזם",
    "דיינרס לא עובד והשירות היה גרוע", "ההעברה הבנקאית לא עובדת ואני גם לא מבין על מה החוב",
    "מקס לא עובד", "המוצר לא עובד", "המסופון לא עובד", "כרטיס המועדון לא עובד", "זה לא עובד",
    "הכרטיס של מקס מהמכירות לא עובד",
])
def test_still_dispute(text):
    assert _d(text).intent is Intent.DISPUTE


def test_debt_unclear_note_kept():
    d = _d("ההעברה הבנקאית לא עובדת ואני גם לא מבין על מה החוב")
    assert "💳" in d.owner_summary and d.stop is Stop.PAUSE


@pytest.mark.parametrize("text,intent", [
    ("שילמתי בהעברה בנקאית", Intent.PAID_CLAIM), ("אשלם בהעברה בנקאית מחר", Intent.PROMISE),
    ("אפשר בהוראת קבע?", Intent.PLAN_REQUEST), ("שילמתי בדיינרס", Intent.PAID_CLAIM),
])
def test_unchanged_routes(text, intent):
    d = _d(text)
    assert d.intent is intent and "payment_failed" not in d.tags


def test_standing_order_claim_unchanged():
    assert "standing_order_claim" in _d("זה בהוראת קבע").tags
    assert "payment_failed" not in _d("הוראת הקבע בוטלה").tags


def test_real_plan_request_next_to_standing_order_failure_not_swallowed():
    d = _d("הוראת קבע לא עובדת, אפשר לפרוס ל-3 תשלומים?")
    assert "payment_failed" not in d.tags
    assert Intent.PLAN_REQUEST in (d.intent, *d.secondary)
