"""מנהל 838 — המשך 837 («נשאר פתוח» א׳–ג׳): שלילת הסרה / שאלה על «STOP» בניסוחים שלא כוסו.

לפני התיקון: «don't want to unsubscribe, how do I pay?» (בלי «I»), «not looking to unsubscribe», «I won't
unsubscribe», «who said anything about unsubscribing?», «what is STOP?», «מה קורה אם אני עונה STOP?» ⇒ OPT_OUT
לצמיתות — לקוח שלא ביקש הסרה הוסר. עכשיו הפסוקית נמחקת לפני ההכרעה; בקשת הסרה אחרת באותה הודעה נשארת.

בדרך נסגר חור של 837: «I don't want to unsubscribe but stop the calls» ירד ל«לא זיהיתי» (התבנית «stop the calls»
מעוגנת לתחילת ההודעה, ואחרי המחיקה נשאר לפניה «but») ⇒ עכשיו הסרה.
"""
import pytest

from app.conversation import Intent, Stop, detect, respond
from evals.harness import build_ctx

NOT_OPTOUT = [
    "don't want to unsubscribe, how do I pay?", "dont wanna unsubscribe, send me the link",
    "I don't wanna unsubscribe", "not looking to unsubscribe", "I'm not looking to unsubscribe, how do I pay?",
    "not trying to opt out, how do I pay?", "who said unsubscribe?", "who said anything about unsubscribing?",
    "I have no intention of unsubscribing", "I would never unsubscribe", "I won't unsubscribe",
    "I wouldn't want to unsubscribe", "I'd rather not unsubscribe, how can I pay?",
    "what is STOP?", 'What is "STOP"?',
    "מה קורה אם אני עונה STOP?", "מה יקרה אם אשלח STOP?", "למה כתוב להשיב STOP?", "מה זה STOP?",
]
STILL_OPTOUT = [
    # דו-משמעי ⇒ נשאר הסרה במכוון (הכיוון הבטוח)
    "no unsubscribe please", "no, unsubscribe please", "I don't not want to unsubscribe",
    "you said I can't unsubscribe", "you don't want to unsubscribe me? fine, I'll report you",
    # בקשת הסרה אחרת באותה הודעה
    "don't want to unsubscribe but stop texting me", "not looking to unsubscribe, just stop calling",
    "I won't unsubscribe but stop texting me", "I won't unsubscribe but stop the calls",
    "I don't want to unsubscribe but stop the calls", "I'm not unsubscribing, just stop the calls",
    "who said unsubscribe? I said STOP", "what is STOP? just stop", "is STOP free? STOP",
    "מה קורה אם אני עונה STOP? הסר", "מה קורה אם אני עונה STOP? תפסיקו לשלוח",
    # השלילה / השאלה על משהו אחר
    "don't want to pay, unsubscribe", "not going to pay. stop", "I won't pay, unsubscribe me",
    "don't want these texts, unsubscribe", "מה זה? STOP", "למה כתוב שאני חייב? STOP", "מה זה ההודעות האלה stop",
    # «stop» אינו מילת ההסרה השלולה בענפי 838
    "i will never stop asking you to unsubscribe me", "I won't stop until you unsubscribe me",
    "I have no intention of unsubscribing until you stop spamming",
    "STOP", "הסר", "I want to unsubscribe",
]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", NOT_OPTOUT)
def test_negated_or_question_is_not_optout(text):
    d = _d(text)
    assert d.intent != Intent.OPT_OUT and d.stop != Stop.PERMANENT, (text, d.intent, d.stop)
    assert Intent.OPT_OUT not in detect(text)


@pytest.mark.parametrize("text", STILL_OPTOUT)
def test_real_optout_survives(text):
    d = _d(text)
    assert d.intent == Intent.OPT_OUT and d.stop == Stop.PERMANENT, (text, d.intent, d.stop)


@pytest.mark.parametrize("text", ["don't want to unsubscribe, how do I pay?", "not trying to opt out, how do I pay?",
                                  "I'd rather not unsubscribe, how can I pay?"])
def test_payment_question_gets_answered(text):
    assert _d(text).intent == Intent.HOW_TO_PAY


def test_end_to_end_customer_stays_reachable(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "מה קורה אם אני עונה STOP?")
    assert svc.db.one("SELECT opted_out FROM customers LIMIT 1")["opted_out"] == 0


def test_end_to_end_real_optout_still_removes(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "I don't want to unsubscribe but stop the calls")
    assert svc.db.one("SELECT opted_out FROM customers LIMIT 1")["opted_out"] == 1
