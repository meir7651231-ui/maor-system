"""מנהל 837 — מבקר 624 (UUUUUUUUUUUUUU 🟠): «unsubscribe» / «STOP» בשלילה בגוף ראשון או בשאלה על ההוראה — לא הסרה.

לפני התיקון: «I don't want to unsubscribe, how do I pay?» / «what happens if I reply STOP?» ⇒ OPT_OUT לצמיתות —
לקוח שכתב במפורש שהוא לא רוצה הסרה ושואל איך משלמים הוסר ולא קיבל עוד קישור. עכשיו הפסוקית השלולה / השאלה
נמחקת לפני ההכרעה; בקשת הסרה אחרת באותה הודעה עדיין מכובדת (הבקרות).
"""
import pytest

from app.conversation import Intent, Stop, detect, respond
from evals.harness import build_ctx

NOT_OPTOUT = ["I don't want to unsubscribe", "I dont want to unsubscribe, how do I pay?",
              "I do not want to unsubscribe",
              "I'm not unsubscribing, how do I pay?", "we are not unsubscribing", "I didn't mean to opt out",
              "we never asked to be removed", "I don't want to unsubscribe from the reminders",
              "i dont want to stop, send me the link", "I don't want you to stop",
              "what happens if I reply STOP?", "what if I text stop?", "why does it say reply STOP?",
              "Why do you say reply 'STOP'?", "I don't want to unsubscribe and I will pay tomorrow"]
STILL_OPTOUT = ["I don't want to unsubscribe but stop texting me", "I don't want to stop paying but unsubscribe",
                "I'm not stopping until you unsubscribe me", "I don't want to stop and unsubscribe me",
                "I don't want to unsubscribe. STOP", "I don't want these, unsubscribe",
                "I don't want to pay, unsubscribe me", "I'm not paying, stop", "I'm not interested, unsubscribe",
                "what happens if I don't pay? stop", "why does it say I owe? STOP",
                "I never asked for this, unsubscribe",
                "I want to unsubscribe", "unsubscribe me please", "STOP", "i dont want to hear from you, stop"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", NOT_OPTOUT)
def test_negated_or_question_is_not_optout(text):
    d = _d(text)
    assert d.intent != Intent.OPT_OUT and d.stop != Stop.PERMANENT, (text, d.intent, d.stop)
    assert Intent.OPT_OUT not in detect(text)


@pytest.mark.parametrize("text", STILL_OPTOUT)
def test_real_optout_in_same_message_survives(text):
    d = _d(text)
    assert d.intent == Intent.OPT_OUT and d.stop == Stop.PERMANENT, (text, d.intent, d.stop)


@pytest.mark.parametrize("text", ["I don't want to unsubscribe, how do I pay?", "I'm not unsubscribing, how do I pay?"])
def test_payment_question_gets_answered(text):
    assert _d(text).intent == Intent.HOW_TO_PAY


def test_end_to_end_customer_stays_reachable(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "I don't want to unsubscribe, how do I pay?")
    assert svc.db.one("SELECT opted_out FROM customers LIMIT 1")["opted_out"] == 0


def test_end_to_end_real_optout_still_removes(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "I don't want to unsubscribe but stop texting me")
    assert svc.db.one("SELECT opted_out FROM customers LIMIT 1")["opted_out"] == 1
