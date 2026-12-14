"""מבקר סבב 550 (🔴, גבי מנוע): בחוב רב-חשבוניות, מספר חשבונית פתוחה נקרא כסכום ששולם ⇒ «חלק מהסכום (1,002 ₪)».

[מאומת] `app/conversation.py` → `extract_paid_amount` / `extract_paid_in_debt` (דרך `respond`): המספר אחרי «שילמתי
את» נלקח כסכום בלי לבדוק אם הוא מספר של אחת החשבוניות הפתוחות (`ctx.invoices[*].number`). חוב: 1001=1,200 ₪,
1002=300 ₪, 1003=500 ₪ (סה״כ 2,000):
«שילמתי את 1002» ⇒ paid=1,002 ₪ ⇒ ללקוחה «רשמנו שהעברתם חלק מהסכום (1,002 ₪)… לגבי היתרה», לבעלים «טוען/ת
ששילם/ה חלק (1,002 ₪) מתוך 2,000 ₪» · «שילמתי 1001 ו-1002» ⇒ 1,001 ₪ · «paid 1002 and 1003» ⇒ 1,002 ₪.
ובכיוון השני: «שילמתי את חשבונית 1002» / «I paid invoice 1002» ⇒ אין סכום ⇒ «טוען/ת ששילם/ה 2,000 ₪» (כל החוב,
וההשהיה על כל הלקוח) — אף שהלקוחה נקבה בחשבונית של 300 ₪.
מצופה: מספר שתואם חשבונית פתוחה ⇒ לא סכום; אם מצוין — הסכום/החשבונית האלה בכרטיס (300 ₪ / «חשבונית 1002»),
לא סכום מומצא ולא כל החוב.
✓ נבדק בלי ממצא: «שילמתי 300» ⇒ חלק 300 מתוך 2,000; «שילמתי את הכל» ⇒ 2,000; «אני חולקת על 1003» ⇒ dispute
(השהיה כללית — מתועדת). ℹ️ «איזו חשבונית?» / «1003 לא שלי» ⇒ unknown + כרטיס «לא זיהיתי» (לא טעות בטוחה).
רכיב: app/conversation.py → `extract_paid_amount` / `extract_paid_in_debt` (סינון מספרי חשבוניות) ; סיכום הבעלים.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from app.conversation import OpenInvoice, respond
from evals.harness import build_ctx

INV = (OpenInvoice("1001", 120000), OpenInvoice("1002", 30000), OpenInvoice("1003", 50000))


def _r(text):
    return respond(text, replace(build_ctx({}), invoices=INV))


def test_control_amount_partial():
    r = _r("שילמתי 300")
    assert r.paid_agorot == 30000 and "חלק (300 ₪) מתוך 2,000 ₪" in r.owner_summary


def test_control_paid_all():
    assert _r("שילמתי את הכל").paid_agorot == 200000


@pytest.mark.parametrize("text", ["שילמתי את 1002", "שילמתי 1001 ו-1002", "paid 1002 and 1003"])
def test_invoice_number_not_amount(text):
    r = _r(text)
    assert r.paid_agorot not in (100100, 100200, 100300), (text, r.paid_agorot)


@pytest.mark.parametrize("text", ["שילמתי את חשבונית 1002", "I paid invoice 1002"])
def test_named_invoice_not_whole_debt(text):
    assert "ששילם/ה 2,000 ₪" not in _r(text).owner_summary


@pytest.mark.parametrize("text", ["שילמתי את חשבונית 1002", "I paid invoice 1002", "שילמתי את 1002"])
def test_named_invoice_amount_in_summary(text):
    """גבי backend (14.12): החשבונית שנקבה ⇒ הסכום שלה (300 ₪) + מספרה בכרטיס."""
    r = _r(text)
    assert r.paid_agorot == 30000 and "חשבונית 1002" in r.owner_summary, (text, r.owner_summary)


def test_two_invoices_sum():
    assert _r("paid 1002 and 1003").paid_agorot == 80000


@pytest.mark.parametrize("text,amt", [("שילמתי 1002 ₪", 100200), ("שילמתי ₪1002", 100200), ("שילמתי 300", 30000)])
def test_control_currency_marked_stays_amount(text, amt):
    assert _r(text).paid_agorot == amt
