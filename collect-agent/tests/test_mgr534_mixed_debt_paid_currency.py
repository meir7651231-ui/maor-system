"""מנהל 534 (מבקר 340 YY/XX): סכום ששולם מול חוב מעורב (₪ + $), ו-€-רישא באנגלית.

YY: לקוח חייב 1,200 ₪ + $500. «שילמתי 300 דולר» ⇒ היה: אין סכום ⇒ לבעל העסק «טוען/ת ששילם/ה 1,200 ₪ + $500»
(הכול שולם). עכשיו: «חלק ($300) מתוך 1,200 ₪ + $500». סכום מפורש על חוב מעורב = תמיד חלקי.
XX: «I paid €750» על חוב באירו ⇒ היה מלוא החוב (€-רישא לא נקלט באנגלית). עכשיו €750.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from app.conversation import OpenInvoice, extract_paid_in_debt, respond
from evals.harness import build_ctx


def _ctx(*invs):
    return replace(build_ctx({}), invoices=tuple(invs))


MIXED = _ctx(OpenInvoice("1001", 120000, "ILS"), OpenInvoice("1002", 50000, "USD"))
MIXED_EUR = _ctx(OpenInvoice("1001", 120000, "ILS"), OpenInvoice("1002", 50000, "EUR"))
EUR = _ctx(OpenInvoice("1001", 500000, "EUR"))
ILS = _ctx(OpenInvoice("1001", 120000))


@pytest.mark.parametrize(("text", "agorot", "shown"), [
    ("שילמתי 300 דולר", 30000, "($300)"),
    ("שילמתי 500 דולר", 50000, "($500)"),
    ("I paid $300", 30000, "($300)"),
    ("I paid 300 dollars", 30000, "($300)"),
    ("שילמתי $300", 30000, "($300)"),
    ("שילמתי 300 ₪", 30000, "(300 ₪)"),
    ("שילמתי 2000 ₪", 200000, "(2,000 ₪)"),   # יותר מהחלק השקלי — עדיין חלקי (הדולר פתוח)
])
def test_mixed_debt_amount_in_its_currency(text, agorot, shown):
    r = respond(text, MIXED)
    assert r.paid_agorot == agorot
    assert shown in r.owner_summary and "מתוך 1,200 ₪ + $500" in r.owner_summary


@pytest.mark.parametrize("text", ["שילמתי 300 יורו", "I paid €300"])
def test_mixed_debt_foreign_currency_not_extracted(text):
    """מטבע שאינו בחוב (אירו על ₪+$) ⇒ לא מחולץ, כמו בחוב יחיד."""
    assert respond(text, MIXED).paid_agorot is None


def test_mixed_debt_euro_part():
    r = respond("שילמתי 300 יורו", MIXED_EUR)
    assert r.paid_agorot == 30000 and "(€300)" in r.owner_summary


def test_mixed_debt_two_currencies_said_falls_back_to_shekel():
    """שני מטבעות החוב בהודעה ⇒ כמו קודם (שקל)."""
    assert extract_paid_in_debt("שילמתי 300 ₪ ו-100 דולר", ("ILS", "USD")) == (30000, "ILS")


def test_mixed_debt_bare_number_unchanged():
    """בלי מטבע ⇒ שקל, כמו קודם."""
    assert extract_paid_in_debt("שילמתי 300", ("ILS", "USD")) == (30000, "ILS")


@pytest.mark.parametrize(("ctx", "text", "agorot"), [
    (EUR, "I paid €750", 75000), (EUR, "I paid € 750", 75000), (EUR, "I paid 750€", 75000),
    (EUR, "I paid 750 eur", 75000),
    (ILS, "I paid €750", None),       # אירו על חוב שקלי ⇒ לא מחולץ
    (ILS, "I paid 750 nis", 75000), (ILS, "I paid 750", 75000),
])
def test_english_euro(ctx, text, agorot):
    assert respond(text, ctx).paid_agorot == agorot


def test_single_currency_path_is_extract_paid_amount():
    assert extract_paid_in_debt("שילמתי 750 דולר", ("USD",)) == (75000, "USD")
    assert extract_paid_in_debt("שילמתי 750", ("ILS", "ILS")) == (75000, "ILS")
