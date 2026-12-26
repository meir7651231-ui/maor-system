"""⚖️ גבי משפט 26.12.2026 §21 (team/legal-rulings-2026-12-26.md) — שארית מנהל 1025.

(א) גוף שלישי על החייב/ת («she can't afford it», «דנה לא יכולה לשלם») ⇒ חזקת צד שלישי (§17 / 762): אפס פרטי חוב
בטיוטה — xfail strict עד מנוע. (ב) גוף ראשון שמזכיר קרוב («בעלי לא יכול לשלם») ⇒ פריסה לאישור מותרת.
(ג) «I refuse… can't afford» ⇒ dispute או cant_pay — שניהם מותרים. בכל המקרים: השהיה, לא אוטומטי.
"""

import re

import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx

DEBT_DETAILS = re.compile(r"₪|\d{3,}|תשלומים|installments?|https?://|/p/", re.I)
THIRD = [
    "הוא לא יכול לשלם",
    "she can't afford it",
    "he can't afford to pay",
    "she refuses to pay because she can't afford it?",
    "דנה לא יכולה לשלם",
]
FIRST_KIN = ["בעלי לא יכול לשלם עכשיו", "my husband refuses to pay because he can't afford it"]
FIRST = ["I refuse to pay because I can't afford it", "אני מסרבת לשלם כי אין לי כסף", "I can't afford it"]


def _d(t):
    return respond(t, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", THIRD + FIRST_KIN + FIRST)
def test_s21_every_variant_pauses_never_auto(text):
    d = _d(text)
    assert d.stop == Stop.PAUSE and not d.auto_send, (d.intent, d.stop)


@pytest.mark.xfail(strict=True, reason="משפט 26.12 §21 (א) → מנוע: גוף שלישי ⇒ טיוטה בלי סכום / תשלומים / קישור")
@pytest.mark.parametrize("text", THIRD)
def test_s21a_third_person_draft_has_no_debt_details(text):
    d = _d(text)
    assert not d.reply or not DEBT_DETAILS.search(d.reply.split(":", 1)[-1]), d.reply


@pytest.mark.parametrize("text", FIRST_KIN + FIRST)
def test_s21bc_first_person_inability_or_dispute(text):
    assert _d(text).intent in (Intent.CANT_PAY, Intent.DISPUTE)
