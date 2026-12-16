"""מבקר 612 (IIIIIIIIIIIIII, תקיפת 6545f4e8 · מנהל 821 שסגר את 611): ההתנצלות-כרעש היא התאמה מלאה מרשימה, ולכן
רגרסיית ab3cdb5c נשארת פתוחה בכל ניסוח אחר: «sorry it took me so long, how do I pay?», «סליחה שלא חזרתי אלייך, איך
משלמים?», «סליחה שאני כותבת רק עכשיו, כמה אני חייבת?», «sorry to bother you, how do I pay?», «סליחה על ההטרדה, כמה
אני חייבת?» ⇒ unread_sentence + כרטיס, needs_owner=1 מקצה לקצה. ב-ab3cdb5c^ כל החמישה נקיים (אומת ב-worktree).
בקרות: ניסוחי 611 שנסגרו נקיים; התנצלות + גילוי («sorry for the delay, my husband passed away…») עדיין URGENT.
"""
import pytest

from app.conversation import Escalation, Intent, respond
from evals.harness import build_ctx

REGRESSED = ["sorry it took me so long, how do I pay?", "סליחה שלא חזרתי אלייך, איך משלמים?",
             "סליחה שאני כותבת רק עכשיו, כמה אני חייבת?", "sorry to bother you, how do I pay?",
             "סליחה על ההטרדה, כמה אני חייבת?"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="IIIIIIIIIIIIII: התנצלות מחוץ לרשימת 6545f4e8 ⇒ כרטיס (רגרסיה מ-ab3cdb5c)")
@pytest.mark.parametrize("text", REGRESSED)
def test_apology_variant_stays_clean(text):
    d = _d(text)
    assert d.intent == Intent.HOW_TO_PAY and d.escalate == Escalation.NONE, (d.escalate, d.tags)


@pytest.mark.parametrize("text", ["סליחה על השעה, כמה אני חייבת?", "sorry for the late reply, how do I pay?",
                                  "sorry for the delay, how do I pay?"])
def test_control_611_closed_clean(text):
    assert _d(text).escalate == Escalation.NONE


@pytest.mark.parametrize("text", ["sorry for the delay, my husband passed away, how do I pay?",
                                  "סליחה על העיכוב הייתי מאושפזת כמה אני חייבת?"])
def test_control_apology_plus_disclosure_urgent(text):
    assert _d(text).escalate == Escalation.URGENT


@pytest.mark.xfail(strict=True, reason="IIIIIIIIIIIIII: מקצה לקצה — needs_owner=1 על התנצלות")
@pytest.mark.parametrize("text", ["sorry to bother you, how do I pay?", "סליחה על ההטרדה, כמה אני חייבת?"])
def test_end_to_end_no_card(svc, text):
    svc.sync()
    svc.inbound("sms", "050-1234567", text)
    assert svc.db.one("SELECT needs_owner FROM messages WHERE direction='in'")["needs_owner"] == 0
