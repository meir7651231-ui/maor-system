"""מנהל 815 · מבקר 605 (BBBBBBBBBBBBBB): שער מבני — משפט שלבדו = unknown + כרטיס לא נמחק ע״י שאלת תשלום.

לפני: «מייל עדיף לי. איך משלמים?» ⇒ how_to_pay נקי, קישור ב-SMS, בלי כרטיס. כל תיקון קודם (589 / 603) היה רשימה.
עכשיו: בתשובת how_to_pay נקייה כל משפט נבדק לבדו; לא-מסווג ⇒ כרטיס (הטיוטה נשארת, לא נשלחת לבד); עם מילת ערוץ
שאינה דיווח-קבלה ⇒ channel_pref + השהיה.
"""
import pytest

from app.conversation import Escalation, Intent, Stop, respond
from evals.harness import build_ctx

Q = " איך משלמים?"


def _d(t, **kw):
    return respond(t, build_ctx({"total": 120000, "name": "דנה כהן", **kw}))


CHANNEL = ["מייל עדיף לי.", "וואטסאפ זה הכי נוח לי.", "תעברו למייל בבקשה.", "email works better for me.",
           "WhatsApp is easier for me.", "I'd like to get these by email.", "הסמסים האלה לא מתאימים לי."]


@pytest.mark.parametrize("t", CHANNEL)
def test_channel_sentence_pauses_with_card(t):
    d = _d(t + Q)
    assert d.intent == Intent.HOW_TO_PAY
    assert "channel_pref" in d.tags and "unread_sentence" in d.tags, d.tags
    assert d.stop == Stop.PAUSE and d.escalate == Escalation.NORMAL and not d.auto_send
    assert any("ערוץ" in a for a in d.owner_actions), d.owner_actions


GENERIC = ["אני סובלת מאלימות. כמה אני חייבת?", "יש לי לוקמיה. כמה אני חייבת?", "אני בדיאליזה. איך משלמים?"]


@pytest.mark.parametrize("t", GENERIC)
def test_unclassified_sentence_gets_card_keeps_draft(t):
    d = _d(t)
    assert d.escalate == Escalation.NORMAL and not d.auto_send and "unread_sentence" in d.tags, (d.intent, d.tags)
    assert d.stop == Stop.NONE and "channel_pref" not in d.tags
    assert d.reply  # הטיוטה נשארת — בעל העסק מחליט אם לשלוח
    assert any("לא זוהה" in a and t.split(".")[0] in a for a in d.owner_actions), d.owner_actions


REPORT = ["קיבלתי רק מייל אחד. איך משלמים?", "שלחתם לי מייל אתמול. איך משלמים?",
          "I only got an email yesterday. how do I pay?",
          "ראיתי את הסמס שלכם רק היום. איך משלמים?"]


@pytest.mark.parametrize("t", REPORT)
def test_receipt_report_is_not_channel_pref(t):
    d = _d(t)
    assert "channel_pref" not in d.tags and d.stop == Stop.NONE, (d.tags, d.stop)


CLEAN = ["איך משלמים?", "שלום. איך משלמים?", "תודה רבה על הסבלנות. איך משלמים?", "אני רוצה לשלם. איך משלמים?",
         "כמה אני חייבת?", "how do I pay?", "hi. how do I pay?", "מייל עדיף לי, איך משלמים"]


@pytest.mark.parametrize("t", CLEAN)
def test_clean_question_unchanged(t):
    d = _d(t)
    if d.intent == Intent.HOW_TO_PAY:
        assert "unread_sentence" not in d.tags, (t, d.tags)


def test_auto_send_blocked_in_safe_auto():
    plain = _d("איך משלמים?", approval_mode="safe_auto")
    gated = _d("מייל עדיף לי." + Q, approval_mode="safe_auto")
    assert not gated.auto_send and gated.escalate != Escalation.NONE
    assert plain.escalate == Escalation.NONE


def test_only_unclassified_sentences_no_gate():
    d = _d("מייל עדיף לי. וואטסאפ גם בסדר.")
    assert "unread_sentence" not in d.tags


def test_inbound_pauses_customer_and_reaches_owner(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "וואטסאפ זה הכי נוח לי." + Q)
    assert svc.db.one("SELECT needs_owner FROM messages WHERE direction='in'")["needs_owner"] == 1
    c = svc.db.one("SELECT paused_reason FROM customers WHERE phone LIKE '%1234567'")
    assert c["paused_reason"] == "channel_pref", c["paused_reason"]
