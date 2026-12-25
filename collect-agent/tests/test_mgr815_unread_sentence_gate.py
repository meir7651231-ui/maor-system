"""מנהל 815 · רשת כללית לשורש של 589 / 598 / 603 / 605: משפט שלבדו = unknown + כרטיס לא נמחק ע״י שאלת תשלום.

לפני: «יש לי לוקמיה. כמה אני חייבת?» / «מייל עדיף לי. איך משלמים?» ⇒ how_to_pay נקי, קישור, בלי כרטיס.
עכשיו: בתשובת how_to_pay נקייה כל משפט נבדק לבדו; לא-מסווג ⇒ כרטיס עם הציטוט (הטיוטה נשארת, לא נשלחת לבד).
העדפת ערוץ עצמה נתפסת קודם ב-`channel_pref_605` (גבי מנוע, `tests/test_engine_605_…`) — כאן רק נעילה שהשניים חיים יחד.
"""
import pytest

from app.conversation import Escalation, Intent, Stop, respond
from evals.harness import build_ctx

Q = " איך משלמים?"


def _d(t, **kw):
    return respond(t, build_ctx({"total": 120000, "name": "דנה כהן", **kw}))


CHANNEL = ["מייל עדיף לי.", "וואטסאפ זה הכי נוח לי.", "תעברו למייל בבקשה.", "email works better for me.",
           "WhatsApp is easier for me.", "I'd like to get these by email."]


@pytest.mark.parametrize("t", CHANNEL)
def test_channel_sentence_pauses_with_card(t):
    d = _d(t + Q)
    assert "channel_pref" in d.tags, d.tags
    assert d.stop == Stop.PAUSE and d.escalate != Escalation.NONE and not d.auto_send


def test_channel_mention_outside_the_rules_still_reaches_owner():
    d = _d("הסמסים האלה לא מתאימים לי." + Q)
    assert d.escalate != Escalation.NONE and not d.auto_send, (d.intent, d.tags)


# מנהל 1002: «אני בדיאליזה» עכשיו רגיש (חזק יותר) — נבדק ב-test_mgr1002
GENERIC = ["אני סובלת מאלימות. כמה אני חייבת?", "יש לי לוקמיה. כמה אני חייבת?", "יש לי לימפומה. איך משלמים?"]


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
