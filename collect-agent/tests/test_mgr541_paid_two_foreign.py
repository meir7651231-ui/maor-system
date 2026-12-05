"""מנהל 541 · מבקר 345 FFF: **שני** מטבעות זרים בהודעה, אף אחד מהם אינו מטבע החוב.

באג: «שילמתי 300 דולר ו-200 יורו» על חוב של 1,200 ₪ ⇒ אין תג ⇒ בעל העסק ראה «טוען/ת ששילם/ה 1,200 ₪»
(מלוא החוב), כשכל אחד מהם לבד כבר קיבל 💱 (540). עכשיו: תג `paid_foreign_currency`, שני הסכומים בתצוגה
(«$300 + €200 — במטבע שאינו מטבע החוב»), בלי המרה ובלי paid_agorot. מטבע החוב שנאמר גם הוא ⇒ המסלולים הקיימים."""
from __future__ import annotations

from dataclasses import replace

import pytest

from app.conversation import OpenInvoice, extract_paid_foreign, extract_paid_foreign_parts, respond
from evals.harness import build_ctx


def _ctx(*invs):
    return replace(build_ctx({}), invoices=tuple(invs))


ILS = _ctx(OpenInvoice("1001", 120000, "ILS"))
USD = _ctx(OpenInvoice("1001", 120000, "USD"))
EUR = _ctx(OpenInvoice("1001", 120000, "EUR"))


@pytest.mark.parametrize(("ctx", "text", "shown"), [
    (ILS, "שילמתי 300 דולר ו-200 יורו", "$300 + €200"),
    (ILS, "שילמתי 300 דולר ו 200 יורו", "$300 + €200"),
    (ILS, "I paid $300 and €200", "$300 + €200"),
    (ILS, "העברתי 200 יורו ו-300 דולר", "$300 + €200"),
    (USD, "שילמתי 500 שקל ו-200 יורו", "500 ₪ + €200"),
    (EUR, "I paid 500 nis and $100", "500 ₪ + $100"),
])
def test_two_foreign_flagged(ctx, text, shown):
    d = respond(text, ctx)
    assert "paid_foreign_currency" in d.tags
    assert d.paid_agorot is None
    assert shown in d.owner_summary and "במטבע שאינו מטבע החוב" in d.owner_summary
    assert "לא בוצעה המרה" in d.owner_summary
    assert shown in d.reply


def test_bare_build_ctx_matches_critic():
    r = respond("שילמתי 300 דולר ו-200 יורו", build_ctx({}))
    assert "paid_foreign_currency" in r.tags and "ששילם/ה 1,200" not in r.owner_summary


@pytest.mark.parametrize("text", [
    "שילמתי 300 דולר",               # יחיד ⇒ המסלול של 540
    "שילמתי 300 דולר ו-500 שקל",     # מטבע החוב נאמר ⇒ 341/342
    "שילמתי בדולרים וביורו",          # אין סכום
    "שילמתי 1,200",                  # מטבע החוב בלבד
])
def test_parts_empty_outside_scope(text):
    assert extract_paid_foreign_parts(text, ("ILS",)) == []


def test_parts_unit():
    assert extract_paid_foreign_parts("שילמתי 300 דולר ו-200 יורו", ("ILS",)) == [(30000, "USD"), (20000, "EUR")]
    assert extract_paid_foreign_parts("שילמתי 300.50 דולר ו-200 יורו", ("ILS",)) == [(30050, "USD"), (20000, "EUR")]


def test_single_foreign_api_unchanged():
    # 540 נשאר: extract_paid_foreign לא מנחש בשני מטבעות — הרכבה נעשית ב-respond
    assert extract_paid_foreign("שילמתי 300 דולר ו-100 יורו", ("ILS",)) is None
    assert extract_paid_foreign("שילמתי 300 דולר", ("ILS",)) == (30000, "USD")


@pytest.mark.parametrize("text", ["שילמתי 300 דולר ו-500 שקל", "שילמתי 1,200", "שילמתי"])
def test_debt_currency_paths_bit_identical(text):
    d = respond(text, ILS)
    assert "paid_foreign_currency" not in d.tags
