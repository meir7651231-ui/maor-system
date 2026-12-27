"""מבקר 873 · kkkkkkkkkkkkkkkkkkkkkkk 🔴: דחייה «לא אשלם עכשיו, ...» / «לא אשלם היום, ... אם ...» ⇒ DISPUTE.

תיקון 872 (7b3e8d8f) פתר «לא אשלם באשראי, אשלם מחר» ⇒ PROMISE, ו«לא אשלם היום, אשלם מחר» ⇒ PROMISE (תקין); «לא אשלם
היום, אולי בשבוע הבא» ⇒ deferral_no_commitment (תקין). אבל: «לא אשלם עכשיו, אשלם בשבוע הבא» / «לא אשלם עכשיו, אולי מחר»
/ «לא אשלם היום, אשלם מחר אם אוכל» / «לא אשלם היום, אם אקבל משכורת אשלם מחר» ⇒ DISPUTE 🔴 «חולק/ת על החוב» — לקוח שדוחה
ומבטיח (או מבטיח בהסתייגות) מסומן כמתכחש לחוב.
בקרות: «לא אשלם היום, אשלם מחר» ⇒ PROMISE; «לא אשלם כלום» ⇒ DISPUTE.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

CASES = ["לא אשלם עכשיו, אשלם בשבוע הבא", "לא אשלם עכשיו, אולי מחר",
         "לא אשלם היום, אשלם מחר אם אוכל", "לא אשלם היום, אם אקבל משכורת אשלם מחר"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="kkkkkkkkkkkkkkkkkkkkkkk: «לא אשלם עכשיו, אשלם בשבוע הבא» ⇒ DISPUTE")
@pytest.mark.parametrize("text", CASES)
def test_deferral_not_dispute(text):
    d = _d(text)
    assert d.intent != Intent.DISPUTE, (d.intent, d.tags)


def test_control_promise():
    assert _d("לא אשלם היום, אשלם מחר").intent == Intent.PROMISE


def test_control_dispute():
    assert _d("לא אשלם כלום").intent == Intent.DISPUTE
