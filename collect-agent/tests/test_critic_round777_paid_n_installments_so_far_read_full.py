"""מבקר 777 · RRRRRRRRRRRRRRRRRRRR 🟡: «שילמתי עד עכשיו 3 תשלומים» ⇒ טענת תשלום מלא 1,200 ₪, בלי סימון ספירת-תשלומים.

«שילמתי 2 מתוך 3 תשלומים» / «I paid 2 of the 3 installments» ⇒ partial + installment_count_claim;
אבל «שילמתי עד עכשיו 3 תשלומים», «שילמתי כבר 2 תשלומים» ⇒ PAID_CLAIM בלי תגים, ולבעלים «טוען/ת ששילם/ה 1,200 ₪» —
מספר תשלומים בלי «מתוך» נקרא כתשלום מלא; «I made 3 payments so far» / «I've made 2 payments» ⇒ UNKNOWN.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

SO_FAR = ["שילמתי עד עכשיו 3 תשלומים", "שילמתי כבר 2 תשלומים", "I made 3 payments so far", "I've made 2 payments"]
CONTROLS = ["שילמתי 2 מתוך 3 תשלומים", "I paid 2 of the 3 installments"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="RRRRRRRRRRRRRRRRRRRR: «שילמתי עד עכשיו 3 תשלומים» ⇒ טענת מלא")
@pytest.mark.parametrize("text", SO_FAR)
def test_paid_n_installments_flagged_as_count(text):
    d = _d(text)
    assert "installment_count_claim" in d.tags, (d.intent, d.tags, d.owner_summary)


@pytest.mark.parametrize("text", CONTROLS)
def test_control_n_of_m_flagged(text):
    assert "installment_count_claim" in _d(text).tags
