"""מבקר 786 · AAAAAAAAAAAAAAAAAAAAA 🟠: «it's settled, you should have it already» ⇒ UNKNOWN — תזכורות ממשיכות.

אחרי 962/964/965: «it's settled» / «it's settled, you have it already» ⇒ PAID_CLAIM,
«…, you'll have it Friday» ⇒ PROMISE —
אבל הצירוף הנפוץ «you should have it» (כבר אמור להיות אצלכם) מפיל את כל ההודעה ל-UNKNOWN: «it's settled, you should have
it already», «…, you should have it by now», «settled, you should have received it» ⇒ «❓ הודעה שלא זיהיתי», Stop.NONE.
קיים כבר לפני 964 (worktree 60310ac6^) — לא רגרסיה, שארית 782. בעברית («החוב סגור, אמור להיות אצלכם כבר») ⇒ PAID_CLAIM.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

SHOULD = ["it's settled, you should have it already", "it's settled, you should have it by now",
          "settled, you should have received it"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="AAAAAAAAAAAAAAAAAAAAA: «it's settled, you should have it already» ⇒ UNKNOWN")
@pytest.mark.parametrize("text", SHOULD)
def test_settled_you_should_have_it_is_paid_claim(text):
    assert _d(text).intent is Intent.PAID_CLAIM


@pytest.mark.parametrize("text", ["it's settled, you have it already", "החוב סגור, אמור להיות אצלכם כבר"])
def test_control_paid_claim(text):
    assert _d(text).intent is Intent.PAID_CLAIM


def test_control_future_delivery_promise():
    d = _d("it's settled, you'll have it Friday")
    assert d.intent is Intent.PROMISE and str(d.promise_date) == "2026-11-13"
