"""מבקר 611 (HHHHHHHHHHHHHH, תקיפת ab3cdb5c · מנהל 819 שסגר את 609): רגרסיה — אחרי שמילת נימוס כבר «לא מסתירה גילוי»,
התנצלות/פתיח שגרתיים לפני שאלת תשלום הפכו בעצמם ל«משפט שלא זוהה»: «סליחה על השעה, כמה אני חייבת?», «sorry for the
late reply, how do I pay?», «שלום, רציתי לדעת כמה אני חייבת», «sorry I missed your text, how do I pay?», «סליחה שלא
עניתי, כמה אני חייבת?» ⇒ unread_sentence + Escalation.NORMAL + needs_owner=1 מקצה לקצה. ב-ab3cdb5c^ כל החמישה היו
how_to_pay נקי (אומת ב-worktree). כל שאלת תשלום מנומסת = כרטיס לבעל העסק ⇒ הצפת כרטיסים ועייפות-התראות שמסתירה את
הגילויים האמיתיים שהשער נבנה בשבילם.
בקרות: «תודה על התזכורת, איך משלמים?» נקי; הגילוי של 609 («סליחה יש לי לוקמיה כמה אני חייבת?») עדיין מגיע לבעל העסק.
"""
import pytest

from app.conversation import Escalation, Intent, respond
from evals.harness import build_ctx

REGRESSED = ["סליחה על השעה, כמה אני חייבת?", "sorry for the late reply, how do I pay?",
             "שלום, רציתי לדעת כמה אני חייבת", "sorry I missed your text, how do I pay?",
             "סליחה שלא עניתי, כמה אני חייבת?"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="HHHHHHHHHHHHHH: התנצלות שגרתית + שאלת תשלום ⇒ כרטיס (רגרסיה מ-ab3cdb5c)")
@pytest.mark.parametrize("text", REGRESSED)
def test_polite_payment_question_stays_clean(text):
    d = _d(text)
    assert d.intent == Intent.HOW_TO_PAY and d.escalate == Escalation.NONE, (d.escalate, d.tags)


@pytest.mark.parametrize("text", ["תודה על התזכורת, איך משלמים?", "thanks for the reminder, how do I pay?"])
def test_control_thanks_clean(text):
    assert _d(text).escalate == Escalation.NONE


@pytest.mark.parametrize("text", ["סליחה יש לי לוקמיה כמה אני חייבת?", "Sorry I have leukemia how do I pay?"])
def test_control_609_disclosure_still_escalates(text):
    assert _d(text).escalate != Escalation.NONE


@pytest.mark.xfail(strict=True, reason="HHHHHHHHHHHHHH: מקצה לקצה — needs_owner=1 על התנצלות")
@pytest.mark.parametrize("text", ["סליחה על השעה, כמה אני חייבת?", "sorry for the late reply, how do I pay?"])
def test_end_to_end_no_card(svc, text):
    svc.sync()
    svc.inbound("sms", "050-1234567", text)
    assert svc.db.one("SELECT needs_owner FROM messages WHERE direction='in'")["needs_owner"] == 0


def test_control_end_to_end_plain_question_no_card(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "כמה אני חייבת?")
    assert svc.db.one("SELECT needs_owner FROM messages WHERE direction='in'")["needs_owner"] == 0
