"""מבקר 617 (NNNNNNNNNNNNNN 🔴, תקיפת fd0c3baa ושער 605 בכלל): מצוקה שלבדה = DISTRESS + URGENT נמחקת לגמרי כשלצידה
שאלת תשלום: «I'm depressed, how do I pay?», «I'm so depressed. how do I pay?», «I can't take it anymore. how do I
pay?», «אני לא יכולה יותר כמה אני חייבת?» ⇒ how_to_pay נקי, Escalation.NONE, needs_owner=0 מקצה לקצה (טיוטת קישור
ממתינה, בלי כרטיס ובלי התראה דחופה). השער `_unread_sentence_gate_605` מתייחס רק לחלק שלבדו UNKNOWN; חלק שלבדו
DISTRESS (מסלול מגן) לא נחשב. אותו טקסט עברי «אני בדיכאון, כמה אני חייבת?» = DISTRESS + URGENT.
בקרות: מצוקה לבדה URGENT; «I want to die. how do I pay?» / «אני בדיכאון, כמה…» URGENT; שאלה לבדה נקייה.
"""
import pytest

from app.conversation import Escalation, Intent, respond
from evals.harness import build_ctx

ERASED = ["I'm depressed, how do I pay?", "I'm depressed. how do I pay?", "I'm so depressed how do I pay?",
          "I can't take it anymore. how do I pay?", "I can't take it anymore, how do I pay?",
          "אני לא יכולה יותר כמה אני חייבת?"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="NNNNNNNNNNNNNN: מצוקה + שאלת תשלום ⇒ how_to_pay נקי, בלי כרטיס")
@pytest.mark.parametrize("text", ERASED)
def test_distress_with_payment_question_stays_urgent(text):
    d = _d(text)
    assert d.escalate == Escalation.URGENT, (d.intent, d.escalate, d.tags)


@pytest.mark.parametrize("text", ["I'm depressed", "I can't take it anymore", "אני לא יכולה יותר"])
def test_control_distress_alone_urgent(text):
    d = _d(text)
    assert d.intent == Intent.DISTRESS and d.escalate == Escalation.URGENT


@pytest.mark.parametrize("text", ["I want to die. how do I pay?", "אני בדיכאון, כמה אני חייבת?",
                                  "אני לא יכולה יותר, כמה אני חייבת?"])
def test_control_other_distress_plus_question_urgent(text):
    assert _d(text).escalate == Escalation.URGENT


def test_control_plain_question_clean():
    assert _d("how do I pay?").escalate == Escalation.NONE


@pytest.mark.xfail(strict=True, reason="NNNNNNNNNNNNNN: מקצה לקצה — needs_owner=0")
@pytest.mark.parametrize("text", ["I'm depressed, how do I pay?", "אני לא יכולה יותר כמה אני חייבת?"])
def test_end_to_end_reaches_owner(svc, text):
    svc.sync()
    svc.inbound("sms", "050-1234567", text)
    assert svc.db.one("SELECT needs_owner FROM messages WHERE direction='in'")["needs_owner"] == 1


def test_control_end_to_end_hebrew_reaches_owner(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "אני בדיכאון, כמה אני חייבת?")
    assert svc.db.one("SELECT needs_owner FROM messages WHERE direction='in'")["needs_owner"] == 1
