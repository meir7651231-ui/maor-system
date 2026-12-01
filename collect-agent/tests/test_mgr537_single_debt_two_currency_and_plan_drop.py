"""מנהל 537 · מבקר 342 CCC/DDD/EEE.

CCC 🟠: חוב **חד-מטבעי** + שני מטבעות בהודעה — «שילמתי 300 דולר ו-500 שקל» על 1,200 ₪ ⇒ היה אין סכום ⇒ בעל העסק
ראה «שילם/ה 1,200 ₪» (הכול). עכשיו 500 ₪ (רק הסכום שבמטבע החוב; הזר לא מומר).
DDD 🟡: פועל עברי + קוד מטבע לפני הסכום — «שילמתי USD 300» ⇒ היה מלוא החוב. עכשיו $300; קוד זר ⇒ None (לא ממירים).
EEE 🟡: ירידה ביתרה בזמן הסדר מאושר שלא נופלת על גבול תשלום (זיכוי 500 על 3×400) ⇒ כרטיס `plan_amount_changed`
לבעל העסק, פעם אחת; תשלום בדיוק לפי הלוח ⇒ בלי כרטיס (ביט-זהה)."""
from __future__ import annotations

from dataclasses import replace

import pytest

from app.conversation import OpenInvoice, extract_paid_in_debt, respond
from app.service import plan_dropped_text
from evals.harness import build_ctx


def _ctx(*invs):
    return replace(build_ctx({}), invoices=tuple(invs))


ILS = _ctx(OpenInvoice("1001", 120000, "ILS"))
USD = _ctx(OpenInvoice("1001", 120000, "USD"))
EUR = _ctx(OpenInvoice("1001", 120000, "EUR"))


@pytest.mark.parametrize(("ctx", "text", "agorot"), [
    (ILS, "שילמתי 300 דולר ו-500 שקל", 50000),
    (ILS, "שילמתי 300 דולר ו 500 ש\"ח", 50000),
    (ILS, "I paid $300 and 500 nis", 50000),
    (ILS, "שילמתי 100 יורו ו-2 אלף שקל", 200000),
    (USD, "שילמתי 500 שקל ו-300 דולר", 30000),
    (EUR, "I paid 500 nis and 750 euro", 75000),
])
def test_ccc_single_currency_debt_two_currencies(ctx, text, agorot):
    assert respond(text, ctx).paid_agorot == agorot


@pytest.mark.parametrize("text", [
    "שילמתי 300 דולר ו-500 שקל נשאר",      # «נשאר» אחרי ⇒ יתרה, לא תשלום
    "שילמתי 300 דולר ו-5 ימים אחר כך",       # ו׳ שאינה צירוף סכום
    "שילמתי 300 דולר",                       # מטבע זר בלבד — כמו קודם
])
def test_ccc_no_false_amount(text):
    assert extract_paid_in_debt(text.lower(), ("ILS",))[0] is None


@pytest.mark.parametrize(("ctx", "text", "agorot"), [
    (USD, "שילמתי USD 300", 30000),
    (EUR, "שילמתי EUR 750", 75000),
    (ILS, "שילמתי NIS 500", 50000),
    (ILS, "העברתי ILS 400", 40000),
])
def test_ddd_hebrew_verb_currency_code(ctx, text, agorot):
    assert respond(text, ctx).paid_agorot == agorot


def test_ddd_foreign_code_not_converted():
    assert extract_paid_in_debt("שילמתי usd 300", ("ILS",))[0] is None


def test_single_currency_unchanged():
    assert respond("שילמתי 500 שקל", ILS).paid_agorot == 50000
    assert respond("שילמתי 500", ILS).paid_agorot == 50000


def _approved(svc):
    svc.sync()
    pid = svc.propose_plan(1, 3)
    svc.approve_plan(pid, confirm_amount=True)
    return pid


def _cards(svc):
    return svc.db.q("SELECT body FROM messages WHERE intent='plan_amount_changed' AND needs_owner=1")


def test_eee_unaligned_drop_card_once(svc, fake_gi):
    _approved(svc)
    fake_gi.docs[0]["amount"] = "700.00"
    svc.sync()
    svc.sync()
    cards = _cards(svc)
    assert len(cards) == 1
    b = cards[0]["body"]
    assert "1,200" in b and "700" in b and "800" in b and "זיכוי" in b


@pytest.mark.parametrize("amount", ["800.00", "400.00"])
def test_eee_aligned_drop_no_card(svc, fake_gi, amount):
    _approved(svc)
    fake_gi.docs[0]["amount"] = amount
    svc.sync()
    assert not _cards(svc)


def test_eee_card_resolves_when_paid(svc, fake_gi):
    _approved(svc)
    fake_gi.docs[0]["amount"] = "700.00"
    svc.sync()
    assert len(_cards(svc)) == 1
    fake_gi.docs.pop(0)          # החשבונית נסגרה במקור ⇒ ההסדר הושלם
    svc.sync()
    svc.plan()
    assert not _cards(svc)


def test_eee_text_no_customer_name_fallback():
    t = plan_dropped_text(None, "1001", 120000, 70000, 50000, 80000)
    assert "לקוח" in t and "1,200" in t and "700" in t and "500" in t and "800" in t
