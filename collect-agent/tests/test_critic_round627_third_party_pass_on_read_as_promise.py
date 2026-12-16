"""מבקר 627 (XXXXXXXXXXXXXX 🟠, פרטיות; ממשיך את מנהל 642–644): «אעביר לה» של צד שלישי נקרא כהבטחת תשלום.
«דנה היא אחותי, אעביר לה», «אני אעביר לה את ההודעה», «אני אעביר לו את ההודעה» ⇒ Intent.PROMISE, Escalation.NONE, PAUSE.
מקצה לקצה: needs_owner=0, paused_reason='promise:until=…', וטיוטת «תודה דנה! … עד איזה תאריך בערך יהיה נוח לכם?» —
פנייה בשם החייבת לאדם אחר, והשהיה על הבטחה שלא ניתנה. מנהל 642 כיסה רק «זה הטלפון של אשתי, אני אעביר לה».
באנגלית «I'll pass the message to her» / «I'll let her know» ⇒ כרטיס (needs_owner=1) — בטוח.
בקרות: «אעביר לך מחר» / «אעביר את הכסף מחר» = PROMISE עם מועד; «זה הטלפון של אמא שלי, אעביר לה» = WRONG_PERSON.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

PASS_ON = ["דנה היא אחותי, אעביר לה", "אני אעביר לה את ההודעה", "אני אעביר לו את ההודעה"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="XXXXXXXXXXXXXX: «אעביר לה» של צד שלישי ⇒ PROMISE בלי כרטיס")
@pytest.mark.parametrize("text", PASS_ON)
def test_pass_on_is_not_promise(text):
    assert _d(text).intent != Intent.PROMISE


@pytest.mark.parametrize("text", ["אעביר לך מחר", "אעביר את הכסף מחר"])
def test_control_transfer_money_is_promise(text):
    d = _d(text)
    assert d.intent == Intent.PROMISE and d.promise_date is not None


def test_control_kin_phone_wrong_person():
    assert _d("זה הטלפון של אמא שלי, אעביר לה").intent == Intent.WRONG_PERSON


@pytest.mark.xfail(strict=True, reason="XXXXXXXXXXXXXX: מקצה לקצה — needs_owner=0 והשהיית הבטחה")
@pytest.mark.parametrize("text", ["אני אעביר לה את ההודעה", "דנה היא אחותי, אעביר לה"])
def test_end_to_end_reaches_owner(svc, text):
    svc.sync()
    svc.inbound("sms", "050-1234567", text)
    assert svc.db.one("SELECT needs_owner FROM messages WHERE direction='in'")["needs_owner"] == 1


def test_control_end_to_end_english_reaches_owner(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "I'll pass the message to her")
    assert svc.db.one("SELECT needs_owner FROM messages WHERE direction='in'")["needs_owner"] == 1
