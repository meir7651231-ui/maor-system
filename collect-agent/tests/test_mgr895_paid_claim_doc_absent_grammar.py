"""מנהל 895 (מבקר 676 · UUUUUUUUUUUUUUUU): טענת תשלום + «המסמך לא אצלי» — דקדוק אחד במקום רשימת ניסוחים.
שם מסמך + שלילה + פועל הגעה, או העדר עם סמן המתנה («עדיין» / «still» / «yet») ⇒ receipt_request בכרטיס.
בלי סמן המתנה («אין קבלה», «I don't have a receipt») ⇒ לא (ייתכן «אין אסמכתא»)."""
import pytest

from app.conversation import _doc_absent_895, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


RECEIPT = ["paid, the receipt never arrived", "paid, receipt didn't arrive", "paid, receipt hasn't arrived yet",
           "paid, my receipt was not sent", "paid, the receipt still hasn't come", "I paid, receipt not received yet",
           "paid, the receipt never showed up", "paid, I still don't have the receipt",
           "paid, we don't have the receipt yet", "paid, receipt didn’t arrive",
           "שילמתי, עדיין אין קבלה", "שילמתי, עוד אין לי קבלה", "שילמתי, קבלה עוד לא הגיעה",
           "שילמתי, קבלה לא התקבלה", "שילמתי וקבלה עדיין לא נשלחה"]
INVOICE = ["paid, the invoice never came", "paid, invoice has not been sent", "paid, the tax invoice never arrived",
           "paid, I still don't have the invoice", "שילמתי, חשבונית עוד לא הגיעה", "שילמתי, עדיין אין חשבונית"]


@pytest.mark.parametrize("text", RECEIPT)
def test_receipt_absent_reaches_owner(text):
    d = _d(text)
    assert d.intent.name == "PAID_CLAIM" and "receipt_request" in d.tags, (d.intent, d.tags)
    assert "ביקש/ה קבלה" in _pre(d) and "טוען/ת ששילם/ה" in _pre(d)
    assert "קבלה נשלח לכם ברגע שהתשלום יאומת" in d.reply


@pytest.mark.parametrize("text", INVOICE)
def test_invoice_absent_reaches_owner(text):
    d = _d(text)
    assert d.intent.name == "PAID_CLAIM" and "receipt_request" in d.tags, (d.intent, d.tags)
    assert "ביקש/ה חשבונית" in _pre(d)
    assert "את הבקשה לחשבונית העברנו לבעל העסק" in d.reply


@pytest.mark.parametrize("text", [
    "paid, receipt not needed", "paid, receipt arrived thanks", "paid, the receipt came today",
    "paid, receipt attached", "paid, here is the receipt", "paid the invoice", "paid the invoice, not sent by bank",
    "paid in cash, I don't have a receipt", "paid, I still don't have the invoice number",
    "paid, I still don't have a receipt to show",
    "paid, receipt not received by the bank", "paid, the receipt was not sent to you",
    "שילמתי, חשבונית לא נשלחה אליכם", "שילמתי, קבלה לא התקבלה בבנק",
    "שילמתי, הקבלה הגיעה", "שילמתי, מצרף קבלה", "שילמתי במזומן, אין קבלה", "שילמתי, לא צריך קבלה",
    "שילמתי, עדיין אין לי קבלה להראות", "שילמתי את החשבונית"])
def test_no_request(text):
    d = _d(text)
    assert "receipt_request" not in d.tags and "ביקש" not in _pre(d), (d.tags, _pre(d))


@pytest.mark.parametrize("norm,doc", [("the receipt never arrived", "קבלה"), ("invoice wasn't issued", "חשבונית"),
                                      ("עדיינ אינ קבלה", "קבלה"), ("receipt not needed", ""), ("אינ קבלה", "")])
def test_unit(norm, doc):
    assert _doc_absent_895(norm) == doc


def test_amount_and_pause_unchanged():
    a, b = _d("שילמתי 1200"), _d("שילמתי 1200, קבלה עוד לא הגיעה")
    assert (a.intent, a.next_state, a.pause_until, a.stop, a.paid_agorot) == \
        (b.intent, b.next_state, b.pause_until, b.stop, b.paid_agorot)
    assert "1,200" in _pre(b)


def test_end_to_end(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי, עדיין אין קבלה")
    assert "ביקש" in (out.get("owner_summary") or "").split("ההודעה:")[0]
