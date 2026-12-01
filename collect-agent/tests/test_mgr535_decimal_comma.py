"""מנהל 535 (שארית מבקר 337 / «הבא» של 529–534): פסיק עשרוני בסכום ששולם.

עד 535: «שילמתי 12,50» ⇒ 12 ₪ (האגורות אבדו) · «שילמתי 1.200,50» ⇒ **1.20 ₪** (נקודת-האלפים נקראה כעשרונית,
והבעלים ראה «שילם/ה חלק (1.20 ₪)») · «שילמתי 1,5 אלף» ⇒ 1 ₪. עכשיו: פסיק = עשרוני רק עם 2 ספרות בדיוק אחריו
(או ספרה אחת שאחריה «אלף»/k/thousand). «12,500» / «1,200» = אלפים כמו קודם; «300, 50» (רווח), «300,5» בלי
אלף, «300,50 נשאר» (יתרה) ⇒ כמו קודם.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from app.conversation import OpenInvoice, extract_paid_amount, normalize, respond
from evals.harness import build_ctx


def _paid(s: str, cur: str = "ILS"):
    return extract_paid_amount(normalize(s), cur)


@pytest.mark.parametrize(("text", "agorot"), [
    ("שילמתי 12,50", 1250),
    ("שילמתי 12,50 ₪", 1250),
    ("שילמתי 99,99 שקל", 9999),
    ('העברתי 300,50 ש"ח', 30050),
    ("שילמתי 1.200,50", 120050),          # היה 120 (= 1.20 ₪)
    ("שילמתי 1,200,50", 120050),
    ("שילמתי 1,5 אלף", 150000),           # היה 100 (= 1 ₪)
    ("שילמתי 2,5 אלפים", 250000),
    ("I paid 12,50", 1250),
    ("I paid 1,5k", 150000),
    ("שילמתי חצי, 600,50", 60050),
    ("שילמתי 12,50.", 1250),
])
def test_decimal_comma_fixed(text, agorot):
    assert _paid(text) == agorot


@pytest.mark.parametrize(("text", "agorot"), [
    ("שילמתי 1,200", 120000),             # מפריד-אלפים — ללא שינוי
    ("שילמתי 12,500", 1250000),
    ("I paid 1,250", 125000),
    ("שילמתי 1.200", 120000),
    ("שילמתי 12.50", 1250),
    ("שילמתי 300,5", 30000),               # ספרה אחת בלי אלף — לא מנחשים
    ("שילמתי 300, 50 נשאר", 30000),         # רווח אחרי הפסיק = מפריד משפט
    ("שילמתי 300,50 נשאר", 30000),          # יתרה, לא אגורות
    ("שילמתי 300,40 נותרו", 30000),
    ("שילמתי 1.5 אלף", 150000),
    ("שילמתי 2 אלף 300", 230000),
])
def test_unchanged(text, agorot):
    assert _paid(text) == agorot


def test_decimal_comma_usd_debt():
    assert _paid("I paid $12,50", "USD") == 1250


def test_owner_sees_agorot_not_1_20():
    ctx = replace(build_ctx({}), invoices=(OpenInvoice("1001", 500000),))
    r = respond("שילמתי 1.200,50", ctx)
    assert r.paid_agorot == 120050
    assert "1.20 ₪" not in r.owner_summary and "1,200.50" in r.owner_summary
