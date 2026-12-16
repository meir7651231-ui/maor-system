"""מנהל 833 (מבקר 622 · SSSSSSSSSSSSSS 🟠): לקוח שמודיע שהוא רוצה / מוכן לשלם — עם מילה נוספת («עכשיו», «בכרטיס»,
«לסגור את החוב», «I'm ready to pay») — קיבל «לא זיהיתי» וטיוטה ריקה שמחכה לבעל העסק, במקום טיוטת קישור.
התיקון הוא תבנית מעוגנת להודעה כולה; הבקרות נועלות שסייג, מועד, סכום חלקי, שלילה, אמצעי שאינו בקישור ומצוקה
לא נבלעים בה."""
import pytest

from app.conversation import Escalation, Intent, Stop, respond
from evals.harness import build_ctx

READY = [
    "אני רוצה לשלם עכשיו", "רוצה לשלם עכשיו", "אני רוצה לשלם בכרטיס", "אני רוצה לשלם באשראי",
    "אני רוצה לשלם עכשיו בכרטיס אשראי", "אני מוכנה לשלם", "אני מוכן לשלם", "אנחנו מוכנים לשלם את החוב",
    "מוכנה לשלם עכשיו, תודה", "בא לי לשלם", "בא לנו לשלם את זה", "אני רוצה לסגור את החוב",
    "אני רוצה להסדיר את החוב", "מעוניינת לסגור את החשבונית", "אני רוצה לשלם את החשבונית מיד",
    "I'm ready to pay", "Im ready to pay", "I am ready to pay now", "we're ready to pay the bill",
    "I'm ready to settle up", "I want to settle the debt", "I'd like to settle my balance",
    "I'm ready to pay by card, please", "I'd like to pay", "I’d like to pay now",
]

# לא נתפסים: נשארים בדיוק כמו לפני 833 (נמדד מול הקוד הקודם).
NOT_READY = [
    ("אני מוכנה לשלם חצי", Intent.UNKNOWN), ("אני רוצה לשלם מחר", Intent.UNKNOWN),
    ("אני רוצה לשלם היום", Intent.UNKNOWN), ("אני רוצה לשלם במזומן", Intent.UNKNOWN),
    ("אני רוצה לסגור את החשבון", Intent.UNKNOWN), ("אני לא מוכנה לשלם", Intent.UNKNOWN),
    ("לא בא לי לשלם", Intent.UNKNOWN), ("אני לא רוצה לשלם עכשיו", Intent.UNKNOWN),
    ("I'm not ready to pay", Intent.UNKNOWN), ("I'm ready to pay half", Intent.UNKNOWN),
    ("I'd like to pay tomorrow", Intent.UNKNOWN), ("I'd like to pay half", Intent.UNKNOWN),
    ("אני מוכנה לשלם רק אם תתקנו", Intent.DISPUTE), ("אני רוצה לשלם בתשלומים", Intent.PLAN_REQUEST),
    ("בא לי למות, אני מוכנה לשלם", Intent.DISTRESS),
]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", READY)
def test_ready_to_pay_is_clean_how_to_pay(text):
    d = _d(text)
    assert d.intent == Intent.HOW_TO_PAY and d.escalate == Escalation.NONE and d.stop == Stop.NONE


@pytest.mark.parametrize("text,intent", NOT_READY)
def test_qualified_or_negated_not_swallowed(text, intent):
    d = _d(text)
    assert d.intent == intent
    assert d.intent != Intent.HOW_TO_PAY


def test_distress_with_readiness_still_pauses():
    d = _d("בא לי למות, אני מוכנה לשלם")
    assert d.escalate == Escalation.URGENT and d.stop == Stop.PAUSE


@pytest.mark.parametrize("text", ["אני רוצה לשלם עכשיו", "אני מוכנה לשלם", "I'm ready to pay"])
def test_end_to_end_link_draft_waits_for_approval(svc, text):
    svc.sync()
    r = svc.inbound("sms", "050-1234567", text)
    d = svc.db.one("SELECT status, body FROM drafts WHERE id=?", (r["draft_id"],))
    assert d["status"] == "pending_approval" and d["body"]


def test_end_to_end_paused_customer_needs_confirm(svc):
    """622-מנהל: לקוח בהשהיה קשה שכותב «אני מוכנה לשלם» — הטיוטה מסומנת ולא נשלחת בלי אישור מפורש."""
    svc.sync()
    svc.db.x("UPDATE customers SET paused_reason='distress' WHERE id=1")
    r = svc.inbound("sms", "050-1234567", "אני מוכנה לשלם")
    assert "hard_pause_money" in r["tags"] and not r["auto_sent"]
    with pytest.raises(ValueError, match="confirm_pause"):
        svc.inbox.approve_draft(r["draft_id"])
