"""מנהל 893 (מבקר 674 · SSSSSSSSSSSSSSSS): טענת תשלום + בקשת חשבונית / אישור תשלום ⇒ הבקשה מגיעה לבעל העסק.
לפני התיקון: «שילמתי, אשמח לחשבונית» ⇒ כרטיס «ששילם/ה 1,200 ₪» בלבד. רשימה סגורה של פועל-בקשה + מסמך;
החשבונית כשם החוב («שילמתי את החשבונית») ואסמכתא שהלקוח מציג («מצרף אישור תשלום») אינן בקשה.
ללקוח לא מבטיחים חשבונית / אישור — רק שהבקשה הועברה.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text, total=120000):
    return respond(text, build_ctx({"total": total, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


INVOICE = ["שילמתי, אשמח לחשבונית", "העברתי 1200, צריך חשבונית מס", "paid, please send the invoice",
           "שילמתי 1200, אני צריך חשבונית מס קבלה", "שילמתי 1200, תשלחו חשבונית", "שילמתי 1200, חשבונית מס בבקשה",
           "שילמתי 1200, אפשר לקבל חשבונית?", "שילמתי 1200 ועדיין לא קיבלתי חשבונית", "I paid 1200, I need an invoice",
           "I paid 1200, can I get an invoice?", "I paid 1200, please email me the tax invoice"]
CONFIRM = ["שילמתי, תשלחו אישור תשלום", "שילמתי 1200, לא קיבלתי אישור תשלום", "שילמתי 1200, אשמח לקבל אישור על התשלום",
           "I paid 1200, can I get a payment confirmation?", "I paid 1200, please send me a proof of payment"]
RECEIPT = ["שילמתי 1200 — קבלה למייל בבקשה", "שילמתי 1200, יש לכם קבלה?"]


@pytest.mark.parametrize("text,doc", [(t, "חשבונית") for t in INVOICE] + [(t, "אישור תשלום") for t in CONFIRM])
def test_document_request_reaches_owner(text, doc):
    d = _d(text)
    assert d.intent == Intent.PAID_CLAIM
    assert "receipt_request" in d.tags
    assert f"ביקש/ה {doc}" in _pre(d) and "ששילם/ה 1,200 ₪" in _pre(d)
    assert f"את הבקשה ל{doc} העברנו לבעל העסק" in d.reply
    assert "נשלח לכם ברגע" not in d.reply                      # לא מבטיחים מסמך
    assert any(doc in a for a in d.owner_actions)
    assert any("לבדוק בבנק" in a for a in d.owner_actions)      # בדיקת התשלום נשארת


@pytest.mark.parametrize("text", RECEIPT)
def test_receipt_variants_use_892_wording(text):
    d = _d(text)
    assert "receipt_request" in d.tags and "ביקש/ה קבלה" in _pre(d)
    assert "קבלה נשלח לכם ברגע שהתשלום יאומת" in d.reply


NOT_ASKS = ["שילמתי 1200", "שילמתי את החשבונית", "שילמתי 1200 על חשבונית 1234", "שילמתי 1200, קיבלתי את החשבונית תודה",
            "שילמתי 1200, לא צריך חשבונית", "שילמתי 1200, אל תשלחו חשבונית", "I paid the invoice",
            "I paid invoice 1234", "שילמתי 1200, מצרף אישור תשלום", "שילמתי, שולח לכם אישור תשלום",
            "שילמתי 1200, יש לי אישור תשלום", "שלחו לי חשבונית ושילמתי 1200", "שילמתי 1200, שלחתי קבלה למייל",
            "I paid 1200, I don't need an invoice", "שילמתי 1200, יש לכם קבלה ממני"]


@pytest.mark.parametrize("text", NOT_ASKS)
def test_not_a_request_unchanged(text):
    d = _d(text)
    assert "receipt_request" not in d.tags
    assert "ביקש/ה" not in _pre(d) and "העברנו לבעל העסק" not in d.reply


def test_plain_paid_byte_identical():
    d = _d("שילמתי 1200")
    assert _pre(d).strip() == "דנה כהן טוען/ת ששילם/ה 1,200 ₪. התזכורות הושהו עד שתבדקו."
    assert d.reply.endswith("זה יזרז את הבדיקה.")


def test_receipt_wins_over_invoice_single_note():
    d = _d("שילמתי 1200, איפה הקבלה? ותשלחו חשבונית")
    assert d.tags.count("receipt_request") == 1 and "ביקש/ה קבלה" in _pre(d)


def test_partial_keeps_partial_and_adds_invoice():
    d = _d("שילמתי 600, תשלחו לי חשבונית")
    assert "partial" in d.tags and "receipt_request" in d.tags
    assert "חלק (600 ₪)" in _pre(d) and "ביקש/ה חשבונית" in _pre(d)


def test_state_and_pause_unchanged():
    a, b = _d("שילמתי 1200"), _d("שילמתי 1200, תשלחו חשבונית")
    assert ((a.next_state, a.pause_until, a.stop, a.escalate, a.paid_agorot, a.auto_send)
            == (b.next_state, b.pause_until, b.stop, b.escalate, b.paid_agorot, b.auto_send))


def test_end_to_end(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי, אשמח לחשבונית")
    assert "ביקש/ה חשבונית" in (out.get("owner_summary") or "").split("ההודעה:")[0]
    assert "receipt_request" in out["tags"]
