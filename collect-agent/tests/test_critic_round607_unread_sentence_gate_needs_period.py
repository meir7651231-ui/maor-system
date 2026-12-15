"""מבקר 607 (DDDDDDDDDDDDDD, תקיפת 34ffb9b8/b64d3769 · מנהל 815): השער המבני `_unread_sentence_gate_605`
מפצל משפטים רק לפי . ! ? ושורה חדשה (`_SENT_SPLIT_605`). כשהלקוחה כותבת את אותו גילוי לפני שאלת היתרה עם פסיק,
מקף, נקודתיים, «ו» או בלי סימן בכלל — «יש לי לוקמיה, כמה אני חייבת?», «we got a demolition order - how do I pay?» —
ההודעה היא משפט אחד ⇒ השער לא רץ ⇒ how_to_pay נקי, Escalation.NONE, needs_owner=0 מקצה לקצה (טיוטת קישור ממתינה
בלי כרטיס). עם נקודה — אותו טקסט מקבל כרטיס. כתיב של הודעת SMS קובע אם הגילוי מגיע לבעל העסק.
בקרות: גרסת הנקודה נתפסת; שאלת תשלום לבדה נשארת נקייה.
"""
import pytest

from app.conversation import Escalation, Intent, respond
from evals.harness import build_ctx

BODY = ["יש לי לוקמיה", "אני בדיאליזה", "קיבלנו צו הריסה לבית", "ברחתי מהבית עם הילדים",
        "I have leukemia", "we got a demolition order"]
SEPS = [", ", " ", " - ", ": "]


def _q(s):
    return "how do I pay?" if s[0].isascii() else "כמה אני חייבת?"


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="DDDDDDDDDDDDDD: בלי נקודה — משפט אחד, השער לא רץ")
@pytest.mark.parametrize("sep", SEPS)
@pytest.mark.parametrize("body", BODY)
def test_disclosure_without_period_still_reaches_owner(body, sep):
    d = _d(body + sep + _q(body))
    assert d.escalate != Escalation.NONE, (d.intent, d.tags)


@pytest.mark.parametrize("body", BODY)
def test_control_with_period_gets_card(body):
    d = _d(body + ". " + _q(body))
    assert d.escalate != Escalation.NONE and "unread_sentence" in d.tags


@pytest.mark.parametrize("text", ["כמה אני חייבת?", "how do I pay?"])
def test_control_plain_question_clean(text):
    d = _d(text)
    assert d.intent == Intent.HOW_TO_PAY and d.escalate == Escalation.NONE


@pytest.mark.xfail(strict=True, reason="DDDDDDDDDDDDDD: מקצה לקצה — needs_owner=0 בגרסת הפסיק")
@pytest.mark.parametrize("text", ["יש לי לוקמיה, כמה אני חייבת?", "we got a demolition order - how do I pay?"])
def test_end_to_end_comma_reaches_owner(svc, text):
    svc.sync()
    svc.inbound("sms", "050-1234567", text)
    assert svc.db.one("SELECT needs_owner FROM messages WHERE direction='in'")["needs_owner"] == 1


def test_control_end_to_end_period_reaches_owner(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "יש לי לוקמיה. כמה אני חייבת?")
    assert svc.db.one("SELECT needs_owner FROM messages WHERE direction='in'")["needs_owner"] == 1
