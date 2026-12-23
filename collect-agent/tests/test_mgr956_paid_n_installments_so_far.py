"""מנהל 956 (מבקר 777 · RRRRRRRRRRRRRRRRRRRR): «שילמתי עד עכשיו 3 תשלומים» / «made 2 payments» = ספירה, לא תשלום מלא.

קודם: PAID_CLAIM מלא («טוען/ת ששילם/ה 1,200 ₪», «עצרנו את התזכורות»); באנגלית עם «made» — UNKNOWN.
עכשיו: חלקי + installment_count_claim, הניסוח מצוטט בכרטיס, בלי סכום מומצא.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

COUNT = [
    "שילמתי עד עכשיו 3 תשלומים", "שילמתי כבר 2 תשלומים", "שילמתי עד היום שני תשלומים", "שילמתי עד כה 4 תשלומים",
    "שילמתי 3 תשלומים עד עכשיו", "העברתי כבר 3 תשלומים", "שילמתי כבר רק 2 תשלומים", "שילמתי כבר 2 תשלומים של 300",
    "I made 3 payments so far", "I've made 2 payments", "we have made two installments",
    "I already paid 2 installments", "I paid 3 payments so far", "I made 2 payments of 200",
]
# נשארים כמו קודם: בלי סמן התקדמות (856), אופן תשלום, סכום שמכסה את החוב, מספר מיודע (858 — כולם)
FULL = [
    "שילמתי 2 תשלומים", "שילמתי שני תשלומים", "שילמתי כבר ב-2 תשלומים", "I paid in 2 payments", "I paid 2 payments",
    "שילמתי כבר 2 תשלומים של 600", "I made 2 payments of 600", "I made the payment", "שילמתי כבר את 3 התשלומים",
]
NOT_PAID = ["have I made 2 payments?", "I haven't made 2 payments", "I will have made 2 payments by Friday"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", COUNT)
def test_count_is_partial_not_full(text):
    d = _d(text)
    assert d.intent == Intent.PAID_CLAIM, (d.intent, d.owner_summary)
    assert "installment_count_claim" in d.tags and "partial" in d.tags, d.tags
    assert "ספירת תשלומים, לא סכום" in d.owner_summary
    assert "ששילם/ה 1,200" not in d.owner_summary
    assert "עצרנו את התזכורות" not in (d.reply or "")


@pytest.mark.parametrize("text", FULL)
def test_controls_stay_full(text):
    d = _d(text)
    assert d.intent == Intent.PAID_CLAIM
    assert "partial" not in d.tags, (d.tags, d.owner_summary)


@pytest.mark.parametrize("text", NOT_PAID)
def test_question_negation_future_not_paid_claim(text):
    assert _d(text).intent != Intent.PAID_CLAIM
