"""מנהל 540 · אות לבעל העסק על תשלום במטבע שאינו מטבע החוב.

באג: «שילמתי 300 דולר» / «I paid $300» / «שילמתי 300 יורו» על חוב של 1,200 ₪ ⇒ אין סכום במטבע החוב ⇒
בעל העסק ראה «דנה טוען/ת ששילם/ה 1,200 ₪» (מלוא החוב). עכשיו: תג `paid_foreign_currency`, הסכום הזר בתצוגה
(«$300 — במטבע שאינו מטבע החוב»), בלי המרה ובלי paid_agorot. מטבע החוב שנאמר גם הוא ⇒ המסלולים הקיימים (ביט-זהה)."""
from __future__ import annotations

from dataclasses import replace

import pytest

from app.conversation import OpenInvoice, extract_paid_foreign, respond
from evals.harness import build_ctx


def _ctx(*invs):
    return replace(build_ctx({}), invoices=tuple(invs))


ILS = _ctx(OpenInvoice("1001", 120000, "ILS"))
USD = _ctx(OpenInvoice("1001", 120000, "USD"))
MIX = _ctx(OpenInvoice("1001", 120000, "ILS"), OpenInvoice("1002", 50000, "USD"))


@pytest.mark.parametrize(("ctx", "text", "shown"), [
    (ILS, "שילמתי 300 דולר", "$300"),
    (ILS, "I paid $300", "$300"),
    (ILS, "שילמתי 300 יורו", "€300"),
    (ILS, "העברתי USD 300", "$300"),
    (USD, "שילמתי 500 שקל", "500 ₪"),
    (USD, "I paid 750 euro", "€750"),
    (MIX, "שילמתי 200 יורו", "€200"),
])
def test_foreign_currency_flagged(ctx, text, shown):
    d = respond(text, ctx)
    assert "paid_foreign_currency" in d.tags
    assert d.paid_agorot is None
    assert shown in d.owner_summary and "במטבע שאינו מטבע החוב" in d.owner_summary
    assert "ששילם/ה 1,200" not in d.owner_summary   # לא «הכול»
    assert shown in d.reply


@pytest.mark.parametrize(("ctx", "text"), [
    (ILS, "שילמתי 300"),                     # בלי מטבע ⇒ מטבע החוב (חלקי, כמו קודם)
    (ILS, "שילמתי 300 שקל"),
    (ILS, "שילמתי"),
    (ILS, "שילמתי 300 דולר ו-500 שקל"),      # 342 CCC — מטבע החוב נאמר ⇒ 500 ₪
    (USD, "שילמתי 300 דולר"),
    (MIX, "שילמתי 300 דולר"),                # 340 YY — דולר הוא מטבע בחוב
    (MIX, "שילמתי 300 דולר ו-500 שקל"),      # 341 AAA
])
def test_debt_currency_paths_unchanged(ctx, text):
    assert "paid_foreign_currency" not in respond(text, ctx).tags


def test_helper_requires_amount():
    assert extract_paid_foreign("שילמתי בדולרים", ("ILS",)) is None
    assert extract_paid_foreign("שילמתי 300 דולר", ("ILS",)) == (30000, "USD")
    assert extract_paid_foreign("שילמתי 300 דולר ו-100 יורו", ("ILS",)) is None   # שני מטבעות זרים — לא מנחשים
