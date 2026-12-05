"""מנהל 536 · מבקר 341 AAA/BBB — תשלום בשני מטבעות בהודעה אחת על חוב מעורב, וקוד-מטבע לפני הסכום.

AAA: «שילמתי 300 דולר ו-500 שקל» / «I paid $300 and 500 nis» על 1,200 ₪ + $500 ⇒ היה אין סכום ⇒ לבעל העסק
«טוען/ת ששילם/ה 1,200 ₪ + $500» (הכול). עכשיו: «חלק (500 ₪ + $300)»; paid_agorot = החלק השקלי.
BBB: «I paid EUR 750» / «I paid USD 300» ⇒ היה מלוא החוב. עכשיו €750 / $300.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from app.conversation import OpenInvoice, extract_paid_parts, respond
from evals.harness import build_ctx


def _ctx(*invs):
    return replace(build_ctx({}), invoices=tuple(invs))


MIXED = _ctx(OpenInvoice("1001", 120000, "ILS"), OpenInvoice("1002", 50000, "USD"))
TRIPLE = _ctx(OpenInvoice("1001", 120000, "ILS"), OpenInvoice("1002", 50000, "USD"), OpenInvoice("1003", 40000, "EUR"))
EUR = _ctx(OpenInvoice("1001", 500000, "EUR"))
USD = _ctx(OpenInvoice("1001", 500000, "USD"))
ILS = _ctx(OpenInvoice("1001", 120000, "ILS"))
ALL = "ששילם/ה 1,200 ₪ + $500. התזכורות"


@pytest.mark.parametrize(("text", "shown"), [
    ("שילמתי 300 דולר ו-500 שקל", "חלק (500 ₪ + $300)"),
    ("שילמתי 500 שקל ו-300 דולר", "חלק (500 ₪ + $300)"),
    ("I paid $300 and 500 nis", "חלק (500 ₪ + $300)"),
    ("I paid 500 nis and $300", "חלק (500 ₪ + $300)"),
    ("שילמתי 300 דולר ו-2 אלף שקל", "חלק (2,000 ₪ + $300)"),
    ("שילמתי 300 דולר + 500 ₪", "חלק (500 ₪ + $300)"),
])
def test_two_currencies_both_shown(text, shown):
    r = respond(text, MIXED)
    assert ALL not in r.owner_summary
    assert shown in r.owner_summary


@pytest.mark.parametrize("text", [
    "שילמתי 300 דולר ונשארו 500 שקל",          # יתרה, לא תשלום
    "שילמתי 300 דולר ועוד 500 שקל אשלם מחר",   # עתידי
])
def test_second_amount_not_paid_is_ignored(text):
    r = respond(text, MIXED)
    assert r.paid_agorot == 30000
    assert "חלק ($300)" in r.owner_summary


def test_triple_debt_two_currencies():
    parts = extract_paid_parts("I paid €100 and $200", tuple(i.currency for i in TRIPLE.invoices))
    assert sorted(c for _, c in parts) == ["EUR", "USD"]


def test_single_currency_debt_unchanged():
    assert extract_paid_parts("שילמתי 300 דולר ו-500 שקל", ("ILS",)) == []
    assert respond("שילמתי 500 שקל", MIXED).paid_agorot == 50000
    assert respond("שילמתי 300 דולר", MIXED).paid_agorot == 30000
    assert respond("שילמתי 500", ILS).paid_agorot == 50000


@pytest.mark.parametrize(("ctx", "text", "agorot"), [
    (EUR, "I paid EUR 750", 75000), (EUR, "I paid eur750", 75000), (USD, "I paid USD 300", 30000),
    (USD, "I paid usd 1,200.50", 120050), (ILS, "I paid nis 500", 50000),
])
def test_currency_code_prefix(ctx, text, agorot):
    assert respond(text, ctx).paid_agorot == agorot


@pytest.mark.parametrize(("ctx", "text"), [(ILS, "I paid USD 300"), (ILS, "I paid EUR 750"), (EUR, "I paid USD 300")])
def test_foreign_code_prefix_not_extracted(ctx, text):
    assert respond(text, ctx).paid_agorot is None   # לא ממירים מטבע — כמו «$300» על חוב שקלי
