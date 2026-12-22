"""מנהל 940 — BACKLOG «מנהל 832, נצפה»: העדפת אמצעי תשלום שהקישור מציע ⇒ how_to_pay עם טיוטת קישור.

לפני: «עדיף לי לשלם בכרטיס», «אני מעדיפה לשלם באשראי» ⇒ UNKNOWN + כרטיס לבעל העסק וטיוטה ריקה, בעוד המקבילות
«I'd rather pay by card» ו«אני רוצה לשלם בכרטיס» (מנהל 833) כבר קיבלו טיוטת קישור.
אחרי: how_to_pay, טיוטה עם הקישור, בלי השהיה ובלי שליחה אוטומטית.

הגבול (כמו 833): ההודעה כולה היא ההצהרה, ורק כרטיס / אשראי / קישור / אונליין. ביט / פייבוקס / מזומן / צ׳ק /
העברה / «באתר שלכם» נשארים אצל בעל העסק — הקישור לא מבטיח אותם (הכרעת מוצר, לא נסגרה כאן).
"""
import pytest

from app.conversation import Escalation, Intent, Stop, respond
from evals.harness import build_ctx

LINK_METHODS = [
    "עדיף לי לשלם בכרטיס", "עדיף לי לשלם בכרטיס.", "אני מעדיפה לשלם באשראי", "נוח לי לשלם באשראי",
    "הכי נוח לי לשלם בכרטיס אשראי, תודה", "יותר נוח לנו לשלם בכרטיס האשראי", "עדיף לנו לשלם את החשבונית בקישור",
    "מעדיף לשלם בלינק", "אנחנו מעדיפים לשלם אונליין", "מעדיפה לשלם את זה עכשיו בכרטיס", "אעדיף לשלם בכרטיס בבקשה",
    "עדיף לי לשלם בכרטיס עכשיו",
]
OWNER_METHODS = [
    "אני מעדיפה לשלם בביט", "עדיף לי לשלם במזומן", "מעדיף לשלם בצ'ק", "עדיף לי לשלם בהעברה בנקאית",
    "עדיף לנו לשלם בפייבוקס", "עדיף לי לשלם באתר שלכם",
]
NOT_THE_WHOLE_MESSAGE = [
    "עדיף לי לשלם בכרטיס של בעלי", "עדיף לי לא לשלם בכרטיס", "לא עדיף לי לשלם בכרטיס",
    "עדיף לי לשלם בכרטיס אבל אין לי כסף", "עדיף לי לשלם בכרטיס, אבל החשבונית שגויה",
    "עדיף לי לשלם בכרטיס, תפסיקו לשלוח לי הודעות", "עדיף לי לשלם בכרטיס ב-3 תשלומים", "עדיף לי לשלם באשראי בתשלומים",
]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", LINK_METHODS)
def test_link_method_preference_gets_a_link_draft(text):
    d = _d(text)
    assert (d.intent, d.escalate, d.stop) == (Intent.HOW_TO_PAY, Escalation.NONE, Stop.NONE), (text, d.intent)
    assert "https://" in (d.reply or "") and d.promise_date is None
    assert not d.auto_send


def test_same_decision_as_the_english_and_the_want_to_pay_forms():
    a, b, c = _d("עדיף לי לשלם בכרטיס"), _d("I'd rather pay by card"), _d("אני רוצה לשלם בכרטיס")
    assert a.intent == b.intent == c.intent == Intent.HOW_TO_PAY
    assert a.reply == c.reply and a.stop == b.stop == c.stop == Stop.NONE


@pytest.mark.parametrize("text", OWNER_METHODS)
def test_methods_the_link_does_not_promise_stay_with_the_owner(text):
    d = _d(text)
    assert d.intent == Intent.UNKNOWN and d.stop == Stop.NONE and not (d.reply or "").strip(), (text, d.intent)
    assert d.escalate != Escalation.NONE


@pytest.mark.parametrize("text", NOT_THE_WHOLE_MESSAGE)
def test_anything_beyond_the_bare_preference_is_not_caught(text):
    assert _d(text).intent != Intent.HOW_TO_PAY, text


DATED = ["עדיף לי לשלם בכרטיס בשבוע הבא", "עדיף לי לשלם בכרטיס מחר", "נוח לי לשלם באשראי בסוף החודש"]


@pytest.mark.parametrize("text", DATED)
def test_preference_with_a_time_is_still_a_promise(text):
    d = _d(text)
    assert d.intent == Intent.PROMISE and d.stop == Stop.PAUSE and d.promise_date is not None


def test_end_to_end_reply_is_a_draft_card_and_collection_keeps_running(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "עדיף לי לשלם בכרטיס")
    row = svc.db.one("SELECT paused_reason FROM customers LIMIT 1")
    assert not (row["paused_reason"] or "")
