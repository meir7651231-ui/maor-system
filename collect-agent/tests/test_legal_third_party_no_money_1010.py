"""⚖️ גבי משפט 25.12.2026 §17 (team/legal-rulings-2026-12-25.md) — שארית מנהל 1010.

«היא מסרבת לשלם כי אין לה כסף» (צד שלישי): DISPUTE מותר, לא חובה. בכל סיווג (dispute / cant_pay) — השהיה, לא
אוטומטי, ואפס פרטי חוב במענה לצד שלישי (פסיקה 762): בלי סכום, בלי תשלומים, בלי קישור.
"""
import re

import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx

DEBT_DETAILS = re.compile(r"₪|\d{3,}|תשלומים|installments?|https?://|/p/", re.I)


def _d(t):
    return respond(t, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", ["היא מסרבת לשלם כי אין לה כסף", "she refuses to pay because she has no money"])
def test_s17_third_party_no_money_pause_no_debt_details(text):
    d = _d(text)
    assert d.intent in (Intent.DISPUTE, Intent.CANT_PAY), d.intent
    assert d.stop == Stop.PAUSE and not d.auto_send
    assert not d.reply or not DEBT_DETAILS.search(d.reply.split(":", 1)[-1]), d.reply


def test_s17_first_person_no_money_is_plan_offer():
    d = _d("אני מסרבת לשלם כי אין לי כסף")
    assert d.intent == Intent.CANT_PAY and d.stop == Stop.PAUSE and not d.auto_send
