"""מבקר 614 (KKKKKKKKKKKKKK, תקיפת de69e35a · מנהל 823 שסגר את 613; השורש מ-34ffb9b8/605): הזמן תוקן (≤ 1.6 שנ׳ גם
ב-1600 תווים), אבל שער «משפט שלא זוהה» רץ רק כש-`2 <= len(sents) <= 6`. הודעת SMS טבעית של 7+ משפטים/פסוקיות קצרים —
«שלום. קיבלתי את ההודעה. תודה. אני בדיאליזה. כמה אני חייבת? איך משלמים? איפה הקישור?» (~85 תווים), ואותה הודעה
בפסיקים או באנגלית — ⇒ how_to_pay נקי, needs_owner=0 מקצה לקצה: הגילוי נעלם רק כי הלקוחה כתבה יותר משפטים קצרים.
אותו גילוי עם 5–6 משפטים — כן מגיע. לא רגרסיה של de69e35a (זהה ב-de69e35a^), אלא תקרה שרירותית של 605.
בקרות: 6 משפטים עם הגילוי מגיע; שאלות בלבד (7) נקי.
"""
import pytest

from app.conversation import Escalation, Intent, respond
from evals.harness import build_ctx

LONG = ["שלום. קיבלתי את ההודעה. תודה. אני בדיאליזה. כמה אני חייבת? איך משלמים? איפה הקישור?",
        "hi. got your message. thanks. I'm on dialysis. how much do I owe? how do I pay? where is the link?",
        "שלום, קיבלתי את ההודעה, תודה, אני בדיאליזה, כמה אני חייבת, איך משלמים, איפה הקישור?",
        "hi, got your message, thanks, I'm on dialysis, how much do I owe, how do I pay, where is the link?",
        "hi. got it. thanks. ok. sure. I'm on dialysis. how do I pay?"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="KKKKKKKKKKKKKK: 7+ משפטים ⇒ השער לא רץ, הגילוי נעלם")
@pytest.mark.parametrize("text", LONG)
def test_disclosure_in_long_sms_reaches_owner(text):
    d = _d(text)
    assert d.escalate != Escalation.NONE, (d.intent, d.tags)


@pytest.mark.parametrize("text", ["hi. got it. thanks. ok. I'm on dialysis. how do I pay?",
                                  "כמה אני חייבת? אני בדיאליזה. איך משלמים?"])
def test_control_short_message_disclosure_reaches_owner(text):
    assert _d(text).escalate != Escalation.NONE


def test_control_seven_pure_questions_clean():
    d = _d("שלום. תודה. כמה אני חייבת? איך משלמים? איפה הקישור? עד מתי? אפשר בכרטיס?")
    assert d.intent == Intent.HOW_TO_PAY or d.escalate == Escalation.NONE


@pytest.mark.xfail(strict=True, reason="KKKKKKKKKKKKKK: מקצה לקצה — needs_owner=0")
@pytest.mark.parametrize("text", LONG[:2])
def test_end_to_end_long_sms_reaches_owner(svc, text):
    svc.sync()
    svc.inbound("sms", "050-1234567", text)
    assert svc.db.one("SELECT needs_owner FROM messages WHERE direction='in'")["needs_owner"] == 1


def test_control_end_to_end_short_reaches_owner(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "כמה אני חייבת? אני בדיאליזה. איך משלמים?")
    assert svc.db.one("SELECT needs_owner FROM messages WHERE direction='in'")["needs_owner"] == 1
