"""מנהל 1025 (גבי עיצוב 26.12 → ⚖️ משפט 25.12 §17 תנאי 2, 🟠): צד שלישי — «he refuses to pay because he can't afford it».

היה: CANT_PAY + טיוטת פריסה עם סכום («3 תשלומים חודשיים של 400 ₪») — פרטי חוב לצד שלישי, אפילו כטיוטה (אסור, פסיקה 762).
עכשיו: אותה החלטה כמו «…because she has no money» — DISPUTE + השהיה + כרטיס «צד שלישי כתב/ה ש…», מענה בלי פרטי חוב.
"""
import re

import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx

DEBT_DETAILS = re.compile(r"₪|\d{3,}|תשלומים|installments?|https?://|/p/", re.I)


def _d(t):
    return respond(t, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", [
    "he refuses to pay because he can't afford it",
    "she refuses to pay because she can't afford it",
    "she refuses to pay because she is broke",
    "he refuses to pay since he cannot afford it",
    "הוא מסרב לשלם כי הוא מובטל",
    "היא מסרבת לשלם כי היא מובטלת",
])
def test_third_party_cant_afford_no_debt_details(text):
    d = _d(text)
    assert d.intent == Intent.DISPUTE, d.intent
    assert d.stop == Stop.PAUSE and not d.auto_send
    assert not d.plan
    assert "third_party_cant_pay" in d.tags and "third_person_refusal" in d.tags
    assert d.reply and not DEBT_DETAILS.search(d.reply.split(":", 1)[-1]), d.reply
    assert "צד שלישי כתב/ה ש" in d.owner_summary and "חולק/ת על החוב" not in d.owner_summary
    assert "תשלומים" not in d.owner_summary
    assert text in d.owner_summary


@pytest.mark.parametrize("text", [
    "אני מסרבת לשלם כי אין לי כסף",                       # גוף ראשון ⇒ פריסה (§17 ✅)
    "I can't afford it",
    "my husband refuses to pay because he can't afford it",  # «בעלי» — יכול להיכתב בידי החייב/ת (שארית)
    "בעלי מסרב לשלם כי הוא מובטל",
])
def test_first_person_and_kin_subject_unchanged(text):
    d = _d(text)
    assert d.intent == Intent.CANT_PAY and d.stop == Stop.PAUSE and not d.auto_send
    assert "third_party_cant_pay" not in d.tags


@pytest.mark.parametrize("text,head", [
    ("היא מסרבת לשלם כי אין לה כסף", "צד שלישי כתב/ה ש"),
    ("she refuses to pay because she has no money", "צד שלישי כתב/ה ש"),
    ("she refuses to pay because the work was bad", "חולק/ת על החוב"),
])
def test_existing_third_person_refusals_unchanged(text, head):
    d = _d(text)
    assert d.intent == Intent.DISPUTE and d.stop == Stop.PAUSE
    assert head in d.owner_summary
    assert "third_party_cant_pay" not in d.tags


def test_sensitive_wins_over_third_party_gate():
    d = _d("היא מסרבת לשלם כי היא בבית חולים ואין לה כסף")
    assert "sensitive" in d.tags and "third_party_cant_pay" not in d.tags
    assert d.stop == Stop.PAUSE and not DEBT_DETAILS.search((d.reply or "").split(":", 1)[-1])
