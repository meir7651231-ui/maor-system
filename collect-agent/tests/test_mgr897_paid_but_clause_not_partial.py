"""מנהל 897 (מבקר 677 · VVVVVVVVVVVVVVVV 🔴): «I paid but the invoice didn't come» נרשם כתשלום חלקי.

השורש: `but the / for` נספר כהסתייגות («everything but the last one» = «חוץ מ») בלי לבדוק אם אחריו בא משפט חדש.
עכשיו: הסתייגות רק כשבהמשך הפסוקית אין פועל עזר / שלילה. הכיוון ההפוך: «not the full amount» / «not in full» —
הסתייגות (קודם נרשם תשלום מלא)."""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


CONJUNCTION = ["I paid but the invoice didn't come", "I paid but the receipt hasn't arrived",
               "I paid but the bank never sent anything",
               "I paid everything but the invoice was not sent", "I paid in full but the receipt still isn't here",
               "paid but for some reason it didn't go through on your side", "I paid but the payment won’t show",
               "I paid but the reminders are still coming"]


@pytest.mark.parametrize("text", CONJUNCTION)
def test_but_clause_is_not_partial(text):
    d = _d(text)
    assert d.intent.name == "PAID_CLAIM", d.intent
    assert "partial" not in d.tags and "חלק" not in _pre(d), (d.tags, _pre(d))


@pytest.mark.parametrize("text", ["I paid everything but the invoice didn't come",
                                  "I paid in full but the invoice didn't come"])
def test_full_claim_keeps_full_amount(text):
    d = _d(text)
    assert d.paid_agorot == 120000 and "1,200" in _pre(d), (d.paid_agorot, _pre(d))


# «but the / for» + שם עצם בלבד — נשאר הסתייגות (לולאה 18.11)
EXCEPTION = ["I paid everything but the last invoice", "paid all but the VAT", "I paid everything but for 200",
             "I paid everything except 200", "I paid almost everything"]


@pytest.mark.parametrize("text", EXCEPTION)
def test_real_exception_stays_partial(text):
    d = _d(text)
    assert "partial" in d.tags and d.paid_agorot != 120000, (d.tags, d.paid_agorot, _pre(d))


NOT_FULL = ["I paid but not the full amount", "I paid, not in full", "I paid but not the entire amount",
            "paid, but not fully", "I paid but not the total"]


@pytest.mark.parametrize("text", NOT_FULL)
def test_not_full_is_partial(text):
    d = _d(text)
    assert "partial" in d.tags and d.paid_agorot != 120000, (d.tags, d.paid_agorot, _pre(d))


@pytest.mark.parametrize("text", ["I paid in full", "I paid the full amount", "שילמתי הכל", "I paid 1200"])
def test_plain_full_claim_unchanged(text):
    d = _d(text)
    assert "partial" not in d.tags and d.paid_agorot == 120000


def test_document_complaint_survives_alongside():
    """896 + 897 יחד: «I paid but the invoice didn't come» ⇒ לא חלקי, והתלונה על החשבונית מגיעה לבעל העסק."""
    d = _d("I paid but the invoice didn't come")
    assert "receipt_request" in d.tags and "ביקש/ה חשבונית" in _pre(d)
