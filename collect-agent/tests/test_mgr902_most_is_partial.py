"""מנהל 902 (שארית 901 (ג)): «שילמתי רוב החוב» / «שילמתי את הרוב» / «שילמתי אבל לא לגמרי» ⇒ נרשם 1,200 ₪ מלא.

«רוב» כמושא צמוד לפועל התשלום, «the majority / the bulk», ו-«לא לגמרי / לא ממש הכול / לא בדיוק הכול» = הסתייגות ⇒
חלקי בלי סכום. מה שבמכוון לא השתנה ננעל כאן: «רוב» שאינו מושא התשלום, «לא לגמרי הבנתי», «הכול לגמרי».
שארית 901 (ב) — שלילה רחוקה («לא שילמתי את הכול») — אינה טענת תשלום: נשארת «לא זוהה» לבעל העסק (ננעל).
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", [
    "שילמתי רוב החוב", "שילמתי את הרוב", "כבר שילמתי את הרוב", "שילמנו את רובו", "שילמתי את רוב הסכום",
    "שילמתי לא לגמרי", "שילמתי אבל לא לגמרי", "שילמתי אבל לא ממש הכול", "שילמתי, לא בדיוק את הכל",
    "I paid the majority", "I paid the majority of it", "I paid the bulk",
])
def test_most_is_partial(text):
    d = _d(text)
    assert d.intent.value == "paid_claim", d.intent
    assert "partial" in d.tags and d.paid_agorot is None, (d.tags, d.paid_agorot)
    assert "חלק" in (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.parametrize("text", [
    "שילמתי הכל", "רוב הלקוחות שלי שילמו, שילמתי הכל", "שילמתי רוב הפעמים בזמן, שילמתי הכל",
    "לא לגמרי הבנתי, שילמתי הכול", "שילמתי הכול לגמרי", "The majority of my clients paid, I paid everything",
])
def test_full_payment_stays_full(text):
    d = _d(text)
    assert d.intent.value == "paid_claim", d.intent
    assert "partial" not in d.tags and d.paid_agorot == 120000, (d.tags, d.paid_agorot)


@pytest.mark.parametrize("text", [
    "לא שילמתי את הכול", "לא הצלחתי לשלם הכול", "עוד לא שילמתי הכל", "I haven't paid it all", "I didn't pay everything",
])
def test_far_negation_is_not_a_payment_claim(text):
    d = _d(text)
    assert d.intent.value != "paid_claim" and d.paid_agorot is None, (d.intent, d.paid_agorot)
