"""מנהל 894 (מבקר 675 · TTTTTTTTTTTTTTTT, שארית 892/893): טענת תשלום + תלונה על קבלה / חשבונית בסדר מילים אחר.
לפני התיקון: «שילמתי, הקבלה לא הגיעה» / «שילמתי, איפה החשבונית?» / «שילמתי ואין לי קבלה» / «שילמתי, הקבלה שגויה» /
«paid, never got the invoice» ⇒ כרטיס «טוען/ת ששילם/ה 1,200 ₪» בלי מילה על התלונה, אף שאותן הודעות לבד נקלטות.
עכשיו: תג receipt_request + תוספת לכרטיס + פעולה + משפט ללקוח. «הקבלה שגויה» מקבל נוסח נפרד (לא «ביקש/ה קבלה»).
"""
import pytest

from app.conversation import WRONG_RECEIPT_894, _doc_asked_893, respond
from evals.harness import build_ctx


def _d(text, total=120000):
    return respond(text, build_ctx({"total": total, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


RECEIPT = ["שילמתי, הקבלה לא הגיעה", "שילמתי, הקבלה עדיין לא הגיעה", "שילמתי 1200, הקבלה שלי לא הגיעה",
           "שילמתי, הקבלה לא התקבלה", "העברתי 1200, הקבלה לא נשלחה", "שילמתי ואין לי קבלה",
           "שילמתי ועדיין אין לי קבלה", "שילמתי, אין לנו שום קבלה"]
INVOICE = ["שילמתי, איפה החשבונית?", "שילמתי, היכן החשבונית", "שילמתי, החשבונית לא הגיעה",
           "שילמתי, החשבונית עדיין לא הגיעה", "העברתי 1200 ועדיין אין לי חשבונית", "paid, never got the invoice",
           "paid, where is the invoice?", "I paid, where's my tax invoice?", "paid, haven't received an invoice",
           "paid 1200, still waiting for the invoice", "paid, no invoice yet"]
CONFIRM = ["שילמתי, אישור התשלום לא הגיע", "שילמתי, איפה אישור התשלום?", "paid, where is my payment confirmation?"]
WRONG = ["שילמתי, הקבלה שגויה", "שילמתי, הקבלה לא נכונה", "שילמתי 1200, הקבלה שקיבלתי שגויה",
         "שילמתי, הקבלה עם טעות"]
NOT_A_REQUEST = ["שילמתי 1200", "שילמתי, הקבלה הגיעה", "שילמתי, הקבלה הגיעה תודה", "שילמתי, את הקבלה כבר קיבלתי",
                 "שילמתי, אל תשלחו קבלה", "שילמתי אבל אין לי קבלה להראות", "שילמתי, אין לי קבלה לשלוח לכם",
                 "שילמתי, אין לי צורך בקבלה", "שילמתי את החשבונית", "I paid the invoice",
                 "paid, where is the invoice number?", "שילמתי, יש לי קבלה", "שילמתי, מצרף קבלה"]


@pytest.mark.parametrize("text", RECEIPT)
def test_receipt_complaint_reaches_owner(text):
    d = _d(text)
    assert d.intent.name == "PAID_CLAIM" and "receipt_request" in d.tags, (d.intent, d.tags)
    assert "ביקש/ה קבלה" in _pre(d)
    assert any("קבלה" in a for a in d.owner_actions)
    assert "קבלה נשלח לכם ברגע שהתשלום יאומת" in d.reply


@pytest.mark.parametrize("text", INVOICE)
def test_invoice_complaint_reaches_owner(text):
    d = _d(text)
    assert d.intent.name == "PAID_CLAIM" and "receipt_request" in d.tags, (d.intent, d.tags)
    assert "ביקש/ה חשבונית" in _pre(d)
    assert "את הבקשה לחשבונית העברנו לבעל העסק" in d.reply


@pytest.mark.parametrize("text", CONFIRM)
def test_payment_confirmation_complaint_reaches_owner(text):
    d = _d(text)
    assert "receipt_request" in d.tags and "ביקש/ה אישור תשלום" in _pre(d)


@pytest.mark.parametrize("text", WRONG)
def test_wrong_receipt_gets_its_own_wording(text):
    d = _d(text)
    assert _doc_asked_893(text) == WRONG_RECEIPT_894
    assert d.intent.name == "PAID_CLAIM" and "receipt_request" in d.tags
    pre = _pre(d)
    assert "שגויה" in pre and "ביקש/ה קבלה" not in pre
    assert "לבדוק את הקבלה שנשלחה ולתקן אם צריך" in d.owner_actions
    assert "את ההערה על הקבלה העברנו לבעל העסק" in d.reply
    assert "קבלה נשלח לכם" not in d.reply          # לא מבטיחים קבלה חדשה


@pytest.mark.parametrize("text", NOT_A_REQUEST)
def test_not_a_request_is_unchanged(text):
    d = _d(text)
    assert _doc_asked_893(text) == ""
    assert "receipt_request" not in d.tags and "🧾" not in _pre(d)


@pytest.mark.parametrize("text", RECEIPT + INVOICE + CONFIRM + WRONG)
def test_amount_pause_and_state_match_plain_claim(text):
    """התוספת לא משנה סכום, השהיה או מצב — רק תג, כרטיס, פעולה ומשפט ללקוח."""
    d, base = _d(text), _d("שילמתי 1200" if "1200" in text else ("paid" if text.isascii() else "שילמתי"))
    assert ((d.intent, d.next_state, d.pause_until, d.stop, d.escalate, d.paid_agorot, d.auto_send)
            == (base.intent, base.next_state, base.pause_until, base.stop, base.escalate, base.paid_agorot,
                base.auto_send))


def test_partial_claim_keeps_partial_and_adds_receipt():
    d = _d("שילמתי 600, הקבלה לא הגיעה")
    assert "partial" in d.tags and "receipt_request" in d.tags and "600" in _pre(d)


def test_invoice_wrong_stays_dispute():
    """«החשבונית שגויה» היא מחלוקת על החוב — לא נוגעים."""
    assert _d("שילמתי, החשבונית שגויה").intent.name == "DISPUTE"


def test_end_to_end_wrong_receipt(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי, הקבלה שגויה")
    assert "שגויה" in (out.get("owner_summary") or "").split("ההודעה:")[0]
