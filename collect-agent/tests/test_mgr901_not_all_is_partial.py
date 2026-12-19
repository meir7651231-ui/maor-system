"""מנהל 901 (מבקר 679 · XXXXXXXXXXXXXXXX 🔴): «שילמתי אבל לא הכול» ⇒ נרשם 1,200 ₪ מלא.

«לא» נבלע ו«הכול» נקרא כ«שילמתי הכול». עכשיו: כמת-מלא בשלילה צמודה = הסתייגות ⇒ חלקי בלי סכום (כמו «not everything»
באנגלית מאז 897). ושארית בלי מספר («נשארו עוד כמה מאות», «some is still outstanding») ⇒ חלקי (הרחבת 899).
מה שבמכוון לא השתנה ננעל כאן: «לא» שאינו צמוד לכמת, שארית שלולה, סכום מפורש.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", [
    "שילמתי אבל לא הכול", "שילמתי אבל לא הכל", "שילמתי, לא את כל הסכום", "שילמתי, אבל לא את כל החוב",
    "שילמתי עדיין לא הכל", "שילמתי אבל עוד לא הכול", "שילמתי אבל לא עד הסוף", "שילמתי לא במלואו",
    "שילמתי אבל לא את כולו", "שילמתי, נשארו עוד כמה מאות", "שילמתי, נשאר קצת", "שילמתי, נשאר עוד כמה שקלים",
    "I paid most of it", "I paid most of the amount", "I paid, some is still outstanding",
    "I paid, part of it is still open",
])
def test_not_all_is_partial(text):
    d = _d(text)
    assert d.intent.value == "paid_claim", d.intent
    assert "partial" in d.tags and d.paid_agorot is None, (d.tags, d.paid_agorot)
    assert "חלק" in (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.parametrize("text", [
    "שילמתי הכל", "שילמתי הכול, לא נשאר חוב", "שילמתי את כל הסכום, לא נשאר כלום",
    # «לא» שאינו צמוד לכמת
    "לא, שילמתי הכול", "לא נכון, שילמתי את כל החוב", "למה לא? שילמתי הכל", "שילמתי הכול ולא קיבלתי קבלה",
    # סכום מפורש מכריע מול החוב (כמו 899 (ה))
    "שילמתי 1200 אבל לא הכל",
])
def test_full_payment_stays_full(text):
    d = _d(text)
    assert d.intent.value == "paid_claim", d.intent
    assert "partial" not in d.tags and d.paid_agorot == 120000, (d.tags, d.paid_agorot)


@pytest.mark.parametrize("text", ["שילמתי, נשאר לי רק לקבל קבלה", "I paid, most of the time I'm on time"])
def test_not_a_remainder(text):
    assert "partial" not in _d(text).tags
