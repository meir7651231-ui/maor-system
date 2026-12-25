"""מבקר 825 · NNNNNNNNNNNNNNNNNNNNNN 🟠: שארית c624dfe1 (מנהל 1008) — סירוב בגוף שלישי עם המשך / תואר ⇒ UNKNOWN.

1008 תיקן «She refuses to pay» / «היא מסרבת לשלם» / «she refuses to pay this bill» ⇒ DISPUTE. אבל כשיש תואר או המשך:
«he still refuses to pay» / «she absolutely refuses to pay» / «my husband refuses to pay for it» / «he refuses to pay
because the work was bad» / «she refuses to pay anything» / «הוא עדיין מסרב לשלם» / «בעלי מסרב לשלם על זה» ⇒ UNKNOWN —
בלי התרעה, התזכורות ממשיכות. קיים לפני 1008. בקרות: «she refuses to pay this bill» / «היא מסרבת לשלם» ⇒ DISPUTE.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

CASES = ["he still refuses to pay", "my husband refuses to pay for it", "הוא עדיין מסרב לשלם", "בעלי מסרב לשלם על זה"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="NNNNNNNNNNNNNNNNNNNNNN: «he still refuses to pay» ⇒ UNKNOWN")
@pytest.mark.parametrize("text", CASES)
def test_third_person_refusal_variant_is_dispute(text):
    d = _d(text)
    assert d.intent is Intent.DISPUTE, (d.intent, d.tags)


@pytest.mark.parametrize("text", ["she refuses to pay this bill", "היא מסרבת לשלם"])
def test_control_dispute(text):
    assert _d(text).intent is Intent.DISPUTE
