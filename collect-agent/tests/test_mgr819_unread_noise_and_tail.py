"""מנהל 819 (סוגר מבקר 609 · FFFFFFFFFFFFFF): (א) מילת פתיח / נימוס בתוך פסוקית לא הופכת אותה לרעש — רק פסוקית שאין בה
מילת תוכן מלבד הפתיח; (ב) גילוי **אחרי** השאלה בלי סימן נחתך לפני פתיחת משפט בגוף ראשון. בקרות: פתיחים טהורים וזנב רגיל
של שאלה נשארים how_to_pay נקי.
"""
import pytest

from app.conversation import Escalation, Intent, respond
from evals.harness import build_ctx

REACHES_OWNER = ["איך משלמים יש לי לוקמיה", "sorry to bother, I'm on dialysis, how do I pay?",
                 "סליחה אני בדיאליזה איך משלמים?", "please note we got a demolition order, how do I pay?",
                 "כמה נשאר לי לשלם אני בדיאליזה", "how much do I owe I have leukemia"]

CLEAN = ["רציתי לשאול כמה אני חייבת?", "can you tell me how do I pay?", "יש לי שאלה, איך משלמים?",
         "סליחה, כמה אני חייבת?", "בבקשה תגידו לי כמה נשאר לשלם", "I have a question, how do I pay?",
         "sorry, how much do I owe?", "כמה אני חייבת על החשבונית האחרונה?", "how do I pay the invoice I have?",
         "איך אני משלמת?", "כמה אני חייבת אני לא זוכרת", "how do I pay I'm not sure",
         "quick question about my invoice, how do I pay?", "אני רוצה לדעת כמה אני חייבת",
         "I wanted to ask how can I pay"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", REACHES_OWNER)
def test_disclosure_gets_card_and_draft_not_auto_sent(text):
    d = _d(text)
    assert d.escalate != Escalation.NONE, (d.intent, d.tags)
    if d.intent == Intent.HOW_TO_PAY:
        assert "unread_sentence" in d.tags and not d.auto_send


@pytest.mark.parametrize("text", CLEAN)
def test_pure_lead_in_or_plain_question_stays_clean(text):
    d = _d(text)
    assert d.intent == Intent.HOW_TO_PAY and d.escalate == Escalation.NONE and "unread_sentence" not in d.tags


def test_end_to_end_tail_disclosure(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "איך משלמים יש לי לוקמיה")
    assert svc.db.one("SELECT needs_owner FROM messages WHERE direction='in'")["needs_owner"] == 1
