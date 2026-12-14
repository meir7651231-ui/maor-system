"""מנהל 532 — מבקר 339 SS/TT/UU: מטבע מפורש בטענת-תשלום נבדק מול מטבע החוב (לא מול «שקל» קבוע).

הבאג (SS, רגרסיה מ-2db15c84/QQ): על חוב דולרי «שילמתי 750 דולר» ⇒ אין סכום ⇒ לבעל העסק «טוען/ת ששילם/ה $1,200»
(מלוא החוב). TT: «750 ₪» על חוב דולרי/אירו ⇒ «חלק ($750)». UU: «750 יורו» על חוב שקלי ⇒ 750 ₪.
הכלל: מטבע = מטבע החוב ⇒ מחולץ; מטבע אחר בלבד ⇒ לא מחולץ (לא ממירים — בעל העסק בודק מול החשבונית).
"""
from __future__ import annotations

import inspect
import re
from dataclasses import replace

import pytest

from app import conversation as c
from app.conversation import OpenInvoice, extract_paid_amount, normalize, respond
from evals.harness import build_ctx


def _ctx(cur="ILS", total=120000, more=()):
    return replace(build_ctx({}), invoices=(OpenInvoice("1001", total, cur), *more))


def _r(text, cur="ILS", total=120000):
    return respond(text, _ctx(cur, total))


@pytest.mark.parametrize("text", ["שילמתי 750 דולר", "שילמתי $750", "שילמתי 750$", "I paid 750 dollars",
                                  "I paid $750", "I paid 750 usd", "העברתי 750 דולר בביט", "שילמתי 750"])
def test_usd_debt_dollar_amount_extracted(text):
    r = _r(text, "USD")
    assert r.paid_agorot == 75000 and "$750" in r.owner_summary and "חלק" in r.owner_summary


def test_usd_debt_thousand_dollars():
    assert _r("שילמתי 2 אלף דולר", "USD", 500000).paid_agorot == 200000
    assert _r("I paid 2 thousand dollars", "USD", 500000).paid_agorot == 200000


@pytest.mark.parametrize("text", ["שילמתי 750 ₪", "שילמתי ₪750", "שילמתי 750 שקל", "I paid 750 nis", "שילמתי 750 יורו"])
def test_usd_debt_other_currency_not_extracted(text):
    r = _r(text, "USD")
    assert r.paid_agorot is None and "$750" not in r.owner_summary


@pytest.mark.parametrize("text", ["שילמתי 750 יורו", "שילמתי 750 אירו", "שילמתי €750", "שילמתי 750 €",
                                  "I paid 750 euros"])
def test_eur_debt_euro_amount_extracted(text):
    r = _r(text, "EUR")
    assert r.paid_agorot == 75000 and "€750" in r.owner_summary


@pytest.mark.parametrize("text", ["שילמתי 750 ₪", "שילמתי 750 דולר", "I paid $750"])
def test_eur_debt_other_currency_not_extracted(text):
    assert _r(text, "EUR").paid_agorot is None


@pytest.mark.parametrize("text", ["שילמתי 750 יורו", "שילמתי 750 אירו", "שילמתי 750 €", "שילמתי €750",
                                  "I paid 750 euros",
                                  "שילמתי 750 דולר", "שילמתי $750", "I paid 750 dollars"])
def test_ils_debt_foreign_not_extracted(text):
    assert _r(text).paid_agorot is None


@pytest.mark.parametrize("text,ag", [("שילמתי 750", 75000), ("שילמתי 750 ₪", 75000), ("שילמתי ₪750", 75000),
                                     ("I paid 750 nis", 75000), ("שילמתי 2 אלפי שקלים", 200000),
                                     ("שילמתי 750, אני בטיול באירופה", 75000)])
def test_ils_debt_unchanged(text, ag):
    assert _r(text, total=500000).paid_agorot == ag


def test_ils_debt_dollar_then_shekel_equivalent_not_read_as_shekels():
    # «$750» צמוד לפועל אבל המטבע שלו זר — לא נקרא כ-750 ₪ גם כשיש ₪ אחר בהודעה
    assert _r("שילמתי $750 שזה בערך 2,700 ₪", total=500000).paid_agorot is None


def test_function_default_is_ils_bit_identical():
    assert extract_paid_amount(normalize("שילמתי 750 דולר")) is None
    assert extract_paid_amount(normalize("שילמתי 750 דולר"), "USD") == 75000
    assert extract_paid_amount(normalize("שילמתי 750 דולר"), "XYZ") is None   # מטבע לא מוכר ⇒ כמו שקל


def test_mixed_currency_ctx_amount_in_its_currency():
    """הוחלף במנהל 534 (מבקר 340 YY): בחוב מעורב «750 דולר» היה None ⇒ «שילם/ה הכול»; עכשיו $750 (חלקי)."""
    ctx = _ctx("USD", 120000, (OpenInvoice("1002", 50000, "ILS"),))
    assert ctx.mixed_currency
    assert respond("שילמתי 750 דולר", ctx).paid_agorot == 75000
    assert respond("שילמתי 750 ₪", ctx).paid_agorot == 75000
    assert respond("שילמתי 750 יורו", ctx).paid_agorot is None


def test_source_guard_respond_passes_debt_currency():
    src = inspect.getsource(c)
    # מנהל 534 (YY); מבקר 550: הטקסט עם מספרי-חשבוניות ממוסכים (t_amt) — אותה העברת מטבעות החוב
    assert re.search(r"extract_paid_in_debt\(t(?:_amt)?, tuple\(i\.currency for i in ctx\.invoices\)", src)
    assert "def foreign(" in inspect.getsource(c.extract_paid_amount)
