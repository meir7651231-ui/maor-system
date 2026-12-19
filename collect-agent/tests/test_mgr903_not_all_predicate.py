"""מנהל 903 (מבקר 680 · YYYYYYYYYYYYYYYY 🔴, רגרסיה של 901): «לא הכל» עם נשוא משלו אינו הסתייגות מהתשלום.

בדיקות המבקר עצמן ב-`test_critic_round680_…` (ה-xfail הוסר). כאן ננעלים הגבולות: מה שנשאר חלקי ומה שלא.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", [
    "שילמתי הכל, לא הכל היה ברור", "שילמתי, לא הכול היה מובן לי", "שילמתי, אבל לא הכל תקין באתר",
    "שילמתי לא רק חלק, שילמתי הכל", "שילמתי הכל, האתר לא עבד חלק", "I paid not just part, I paid everything",
    "I paid, not everything worked on the site",
])
def test_not_about_the_payment_stays_not_partial(text):
    d = _d(text)
    assert d.intent.value == "paid_claim" and "partial" not in d.tags, (d.intent, d.tags)


@pytest.mark.parametrize("text", [
    "שילמתי אבל לא הכל עבר", "שילמתי חלק, לא הכל", "שילמתי רק חלק", "שילמתי חצי, לא את הכול",
    "I paid, not all was paid by card", "I paid part of it",
])
def test_still_partial(text):
    d = _d(text)
    assert d.intent.value == "paid_claim" and "partial" in d.tags and d.paid_agorot is None, (d.tags, d.paid_agorot)
