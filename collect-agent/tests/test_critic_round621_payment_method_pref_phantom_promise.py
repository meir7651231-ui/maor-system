"""מבקר 621 (RRRRRRRRRRRRRR 🟠): העדפת אמצעי תשלום בעברית בלי שום מועד נקראת כהבטחה.
«עדיף לי לשלם בכרטיס», «אני מעדיפה לשלם בביט», «עדיף לי לשלם במזומן» ⇒ Intent.PROMISE, promise_date=None, Stop.PAUSE.
מקצה לקצה: paused_reason='promise:until=…' (השהיה של יומיים על הבטחה שלא ניתנה), needs_owner=0, אין תשובה ואין קישור.
המקבילה האנגלית «I'd rather pay by card» / «I prefer to pay by card» ⇒ how_to_pay בלי השהיה.
מנהל 256 קבע במכוון ש«עדיף לי לשלם + זמן» («…לחודש הבא», «נוח לי לשלם בסוף החודש») = הבטחה, ו«…ב-3 תשלומים» לא —
אמצעי תשלום בלי זמן לא כוסה.
בקרות: «עדיף לי בעצם לשלם הכל לחודש הבא» = PROMISE; «אפשר לשלם בכרטיס?» = HOW_TO_PAY; אנגלית = HOW_TO_PAY.
"""
import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx

PREF = ["עדיף לי לשלם בכרטיס", "אני מעדיפה לשלם בביט", "עדיף לי לשלם במזומן"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="RRRRRRRRRRRRRR: העדפת אמצעי תשלום ⇒ PROMISE בלי מועד + PAUSE")
@pytest.mark.parametrize("text", PREF)
def test_method_preference_is_not_a_promise(text):
    d = _d(text)
    assert d.intent != Intent.PROMISE and d.stop == Stop.NONE, (d.intent, d.stop, d.promise_date)


@pytest.mark.parametrize("text", ["I'd rather pay by card", "I prefer to pay by card", "אפשר לשלם בכרטיס?"])
def test_control_method_question_is_how_to_pay(text):
    d = _d(text)
    assert d.intent == Intent.HOW_TO_PAY and d.stop == Stop.NONE


@pytest.mark.parametrize("text", ["עדיף לי בעצם לשלם הכל לחודש הבא", "אשלם מחר"])
def test_control_time_preference_is_promise(text):
    assert _d(text).intent == Intent.PROMISE


@pytest.mark.xfail(strict=True, reason="RRRRRRRRRRRRRR: מקצה לקצה — paused_reason=promise:until")
@pytest.mark.parametrize("text", ["עדיף לי לשלם בכרטיס", "אני מעדיפה לשלם בביט"])
def test_end_to_end_no_phantom_promise_pause(svc, text):
    svc.sync()
    svc.inbound("sms", "050-1234567", text)
    reason = svc.db.one("SELECT paused_reason FROM customers LIMIT 1")["paused_reason"]
    assert not (reason or "").startswith("promise")


def test_control_end_to_end_english_not_paused(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "I'd rather pay by card")
    assert svc.db.one("SELECT paused_reason FROM customers LIMIT 1")["paused_reason"] is None
