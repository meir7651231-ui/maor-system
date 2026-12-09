"""מנהל 712 · מבקר 335ℹ️: לקוח עם כמה חשבוניות פתוחות שחולק על אחת — ההשהיה היא ברמת הלקוח, אז גם האחרות נעצרות.
הכרטיס «🔴 … חולק/ת על החוב … התזכורות הושהו» לא אמר את זה ⇒ בעל העסק לא ידע ש-1001 + 1003 (1,500 ₪) עומדות.
עכשיו הכרטיס מפרט: נקב במספר ⇒ «הושהו גם 1001, 1003 (1,500 ₪)»; לא נקב ⇒ «כל 3 החשבוניות הפתוחות: …».
הניסוח בלבד — שום השהיה לא משתנה, והתשובה ללקוח לא נוגעת בו.
"""
from datetime import date

import httpx
import pytest

from app.config import load_settings
from app.conversation import Context, Intent, OpenInvoice, Stop, respond
from app.db import DB
from app.greeninvoice import GreenInvoiceClient
from app.service import CollectService
from tests.conftest import SANDBOX, FakeGreenInvoice, gi_doc

THREE = (OpenInvoice("1001", 1000_00), OpenInvoice("1002", 400_00), OpenInvoice("1003", 500_00))


def ctx(invoices=THREE):
    return Context(today=date(2026, 12, 9), business="סטודיו נוגה", customer_name="דנה לוי", invoices=invoices)


def card(text, invoices=THREE):
    d = respond(text, ctx(invoices))
    assert d.intent is Intent.DISPUTE and d.stop is Stop.PAUSE
    return d.owner_summary


def test_named_invoice_lists_the_others():
    s = card("אני חולקת על חשבונית 1002")
    assert "התזכורות הושהו." in s
    assert "הושהו גם 1001, 1003 (1,500 ₪)" in s
    assert "ההשהיה חלה על כל הלקוח" in s


def test_two_named_lists_the_third():
    assert "הושהו גם 1003 (500 ₪)" in card("אני חולק על 1001 ועל 1002")


@pytest.mark.parametrize("text", ["אני חולק על החוב", "לא הזמנתי כלום", "אני חולקת על 1001, 1002 ו-1003"])
def test_none_or_all_named_lists_everything(text):
    s = card(text)
    assert "ההשהיה חלה על כל 3 החשבוניות הפתוחות: 1001, 1002, 1003 (1,900 ₪)." in s
    assert "הושהו גם" not in s


def test_single_invoice_card_unchanged():
    s = card("אני חולק על החוב", THREE[:1])
    assert s.endswith("התזכורות הושהו.") and "ההשהיה חלה" not in s


def test_no_invoices_card_unchanged():
    assert "ההשהיה חלה" not in card("אני חולק על החוב", ())


def test_amount_in_text_is_not_an_invoice_number():
    """«1,500» / «400 ₪» בהודעה אינם מספר חשבונית ⇒ הרשימה המלאה, לא «הושהו גם»."""
    s = card("אני חולק על החוב, 400 שקל זה לא מה שסיכמנו")
    assert "כל 3 החשבוניות הפתוחות" in s


def test_prefixed_number_matches_by_trailing_digits():
    inv = (OpenInvoice("INV-2041", 300_00), OpenInvoice("INV-2042", 700_00))
    assert "הושהו גם INV-2041 (300 ₪)" in card("אני חולק על חשבונית 2042", inv)


def test_short_number_never_matched():
    """מספר חשבונית של ספרה / שתיים («7») מתנגש עם כל מספר בהודעה ⇒ לא מזהים לפיו."""
    inv = (OpenInvoice("7", 300_00), OpenInvoice("8", 700_00))
    assert "כל 2 החשבוניות הפתוחות: 7, 8 (1,000 ₪)" in card("אני חולק על החוב כבר 7 ימים", inv)


def test_mixed_currency_not_summed():
    inv = (OpenInvoice("1001", 1000_00), OpenInvoice("1002", 200_00, "USD"), OpenInvoice("1003", 500_00))
    s = card("אני חולק על 1001", inv)
    assert "הושהו גם 1002, 1003 ($200 + 500 ₪)" in s


def test_long_list_is_capped():
    inv = tuple(OpenInvoice(str(2000 + i), 100_00) for i in range(8))
    s = card("אני חולק על החוב", inv)
    assert "2000, 2001, 2002, 2003, 2004 ועוד 3 (800 ₪)" in s and "2005" not in s


def test_customer_reply_does_not_mention_other_invoices():
    d = respond("אני חולקת על חשבונית 1002", ctx())
    assert d.reply and "1001" not in d.reply and "1003" not in d.reply and "הושהו גם" not in d.reply


def test_other_intents_untouched():
    for text in ("שילמתי", "הסר", "אשלם מחר"):
        assert "ההשהיה חלה" not in (respond(text, ctx()).owner_summary or "")


def test_end_to_end_card_matches_what_is_actually_held(clock):
    """מקצה לקצה: שלוש חשבוניות לאותה לקוחה, מחלוקת על 1002 ⇒ הכרטיס אומר «הושהו גם 1001, 1003», ובאמת
    אף אחת מהשלוש לא מתוכננת לתזכורת (אחרת הכרטיס היה משקר)."""
    docs = [gi_doc(i, amount=a, client_id="cl1") for i, a in ((1, "1000.00"), (2, "400.00"), (3, "500.00"))]
    gi = GreenInvoiceClient(SANDBOX, "test-id", "test-secret",
                            transport=httpx.MockTransport(FakeGreenInvoice(docs, page_size=5).handler))
    s = load_settings({"BUSINESS_NAME": "סטודיו מאיר", "SMS_SENDER_ID": "StudioMeir",
                       "PAYMENT_LINK": "https://www.greeninvoice.co.il/pay/studio",
                       "PUBLIC_BASE_URL": "https://gabi.example", "REAL_DATA_ALLOWED": "1"})
    svc = CollectService(s, DB(":memory:"), gi=gi, clock=clock)
    svc.sync()
    assert svc.plan()                                   # לפני המחלוקת יש מה לשלוח
    svc.inbound("sms", "050-1234567", "אני חולקת על חשבונית 1002")
    rows = [r["owner_summary"] for r in svc.db.q("SELECT owner_summary FROM drafts")]
    assert any("הושהו גם 1001, 1003 (1,500 ₪)" in (b or "") for b in rows), rows
    assert svc.plan() == []
