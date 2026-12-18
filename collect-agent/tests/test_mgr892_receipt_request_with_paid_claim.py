"""מנהל 892 (מבקר 673 · RRRRRRRRRRRRRRRR): טענת תשלום + בקשת קבלה ⇒ הבקשה מגיעה לבעל העסק והלקוח נענה.
לפני התיקון: «שילמתי 1200, איפה הקבלה?» ⇒ כרטיס «ששילם/ה 1,200 ₪» בלי מילה על הקבלה, וללקוח בלי התייחסות.
רשימה סגורה של בקשה / תלונה; קבלה שהלקוח מציג כאסמכתא («יש לי קבלה», «מצרף קבלה») אינה בקשה.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

NOTE = "ביקש/ה קבלה"
REPLY_NOTE = "קבלה נשלח לכם ברגע שהתשלום יאומת"


def _d(text, total=120000):
    return respond(text, build_ctx({"total": total, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


ASKS = ["שילמתי 1200, איפה הקבלה?", "שילמתי 1200, היכן הקבלה?", "שילמתי 1200, מתי אקבל את הקבלה?",
        "שילמתי 1200, מתי תשלחו קבלה?", "שילמתי 1200, אפשר קבלה?", "שילמתי 1200, אפשר לקבל קבלה?",
        "שילמתי 1200, אפשר לשלוח לי קבלה?", "שילמתי 1200 ועדיין לא הגיעה קבלה", "שילמתי 1200 ולא קיבלתי קבלה",
        "שילמתי, תשלחו קבלה", "שילמתי 1200, תשלחו לי בבקשה את הקבלה", "שילמתי 1200, אשמח לקבלה",
        "שילמתי 1200, אני צריך קבלה", "שילמתי 1200, מחכה לקבלה",
        "I paid 1200, where is my receipt?", "I paid 1200, where's the receipt?",
        "I paid 1200, please send me a receipt", "I paid 1200, can I get a receipt?",
        "I paid 1200 and I need a receipt", "I paid 1200, still waiting for my receipt",
        "I paid 1200 but haven't received a receipt", "שילמתי 1200, קבלה בבקשה", "I paid 1200, receipt please"]


@pytest.mark.parametrize("text", ASKS)
def test_receipt_request_reaches_owner_and_customer(text):
    d = _d(text)
    assert d.intent == Intent.PAID_CLAIM
    assert "receipt_request" in d.tags
    assert NOTE in _pre(d) and "ששילם/ה 1,200 ₪" in _pre(d)
    assert REPLY_NOTE in d.reply
    assert any("קבלה" in a for a in d.owner_actions)
    assert any("לבדוק בבנק" in a for a in d.owner_actions)   # בדיקת התשלום נשארת


NOT_ASKS = ["שילמתי 1200", "שילמתי 1200, יש לי קבלה", "שילמתי 1200, מצרף קבלה", "שילמתי, שולח לכם קבלה",
            "שילמתי 1200, אפשר לשלוח קבלה?", "שילמתי 1200, לא צריך קבלה", "שילמתי 1200 וקיבלתי קבלה",
            "שילמתי 1200, אל תשלחו קבלה", "I paid 1200, I have the receipt", "I paid 1200, I don't need a receipt",
            "I paid 1200, receipt attached"]


@pytest.mark.parametrize("text", NOT_ASKS)
def test_not_a_request_unchanged(text):
    d = _d(text)
    assert "receipt_request" not in d.tags
    assert NOTE not in _pre(d) and REPLY_NOTE not in d.reply


def test_plain_paid_reply_and_summary_byte_identical():
    d = _d("שילמתי 1200")
    assert _pre(d).strip() == "דנה כהן טוען/ת ששילם/ה 1,200 ₪. התזכורות הושהו עד שתבדקו."
    assert d.reply.endswith("זה יזרז את הבדיקה.")


def test_partial_keeps_partial_and_adds_receipt():
    d = _d("שילמתי 600, תשלחו לי קבלה בבקשה")
    assert "partial" in d.tags and "receipt_request" in d.tags
    assert "חלק (600 ₪)" in _pre(d) and NOTE in _pre(d)


def test_overpaid_keeps_warning_and_adds_receipt():
    d = _d("שילמתי 2400, איפה הקבלה?")
    assert "overpaid_claim" in d.tags and "receipt_request" in d.tags
    assert _pre(d).startswith("⚠️") and NOTE in _pre(d)


def test_discount_missing_and_receipt_together():
    d = _d("שילמתי 1200, איפה ההנחה? ואיפה הקבלה?")
    assert "discount_missing_claim" in d.tags and "receipt_request" in d.tags
    assert "הנחה" in _pre(d) and NOTE in _pre(d)


def test_state_and_pause_unchanged():
    a, b = _d("שילמתי 1200"), _d("שילמתי 1200, איפה הקבלה?")
    assert ((a.next_state, a.pause_until, a.stop, a.escalate, a.paid_agorot, a.auto_send)
            == (b.next_state, b.pause_until, b.stop, b.escalate, b.paid_agorot, b.auto_send))


def test_receipt_alone_still_receipt_request():
    d = _d("איפה הקבלה?")
    assert "receipt_request" in d.tags and "ביקש/ה קבלה" in _pre(d)


def test_end_to_end(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי 1200, איפה הקבלה?")
    assert NOTE in (out.get("owner_summary") or "").split("ההודעה:")[0]
    assert "receipt_request" in out["tags"]
