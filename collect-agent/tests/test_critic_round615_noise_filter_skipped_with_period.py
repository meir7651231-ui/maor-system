"""מבקר 615 (LLLLLLLLLLLLLL, תקיפת 5df463ab · מנהל 824 שסגר את 614; שורש 605/607/611/612): מסנן הרעש `_noise_607`
(התנצלות-על-עיכוב, «אין בעיה», «לא בטוחה», «קיבלתי את ההודעה») מוחל רק במסלול הפסוקיות (פסיק). במסלול המשפטים
(נקודה) — `_unread_among_605` — אין סינון: «סליחה על השעה. כמה אני חייבת?», «sorry for the late reply. how do I pay?»,
«אין בעיה. כמה אני חייבת?», «I'm not sure. how do I pay?», «קיבלתי את ההודעה שלכם. כמה אני חייבת?» ⇒ unread_sentence
+ כרטיס, needs_owner=1 מקצה לקצה; אותו טקסט עם פסיק — נקי. כלומר תיקוני 611/612 תקפים רק לפסיק: נקודה מחזירה את
הצפת הכרטיסים. (זהה ב-5df463ab^ — לא רגרסיה של 614.)
בקרות: גרסאות הפסיק נקיות; גילוי עם נקודה («יש לי לוקמיה. כמה אני חייבת?») עדיין מגיע.
"""
import pytest

from app.conversation import Escalation, respond
from evals.harness import build_ctx

NOISE = ["סליחה על השעה", "sorry for the late reply", "אין בעיה", "I'm not sure", "קיבלתי את ההודעה שלכם",
         "רק עכשיו ראיתי את ההודעה", "just saw this"]


def _q(w):
    return "how do I pay?" if w[0].isascii() else "כמה אני חייבת?"


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="LLLLLLLLLLLLLL: מסלול הנקודה בלי מסנן רעש ⇒ כרטיס")
@pytest.mark.parametrize("w", NOISE)
def test_noise_with_period_stays_clean(w):
    d = _d(w + ". " + _q(w))
    assert d.escalate == Escalation.NONE, d.tags


@pytest.mark.parametrize("w", NOISE)
def test_control_noise_with_comma_clean(w):
    assert _d(w + ", " + _q(w)).escalate == Escalation.NONE


@pytest.mark.parametrize("text", ["יש לי לוקמיה. כמה אני חייבת?", "I'm on dialysis. how do I pay?"])
def test_control_disclosure_with_period_escalates(text):
    assert _d(text).escalate != Escalation.NONE


@pytest.mark.xfail(strict=True, reason="LLLLLLLLLLLLLL: מקצה לקצה — needs_owner=1")
@pytest.mark.parametrize("text", ["סליחה על השעה. כמה אני חייבת?", "sorry for the late reply. how do I pay?"])
def test_end_to_end_period_no_card(svc, text):
    svc.sync()
    svc.inbound("sms", "050-1234567", text)
    assert svc.db.one("SELECT needs_owner FROM messages WHERE direction='in'")["needs_owner"] == 0


def test_control_end_to_end_comma_no_card(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "סליחה על השעה, כמה אני חייבת?")
    assert svc.db.one("SELECT needs_owner FROM messages WHERE direction='in'")["needs_owner"] == 0
