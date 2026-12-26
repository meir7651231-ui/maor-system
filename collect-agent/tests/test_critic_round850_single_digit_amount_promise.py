"""מבקר 850 · NNNNNNNNNNNNNNNNNNNNNNN 🟡: הבטחה בסכום חד-ספרתי עם מטבע מפורש ⇒ בלי partial (כאילו כל החוב).

«אשלם 10 מחר» ⇒ partial 10 (תקין), ו-«שילמתי 8 ש"ח» ⇒ PAID_CLAIM partial (תקין). אבל «אשלם 8 ש"ח מחר» / «אשלם 8 שקל
מחר» / «אשלם 9 ₪ מחר» / «I'll pay 8 tomorrow» / «אשלם 5 מחר» ⇒ PROMISE בלי partial — לבעלים «התחייב/ה לשלם עד 9.11»
כאילו יגיעו כל 1,200 ₪, והתזכורות מושהות על 8 ₪. בלי מטבע («אשלם 8 מחר») — אולי שעה, מובן; עם ש"ח / ₪ / שקל — סכום
ברור.
בקרות: «אשלם 10 מחר» ⇒ partial; «שילמתי 8 ש"ח» ⇒ partial.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

CASES = ['אשלם 8 ש"ח מחר', "אשלם 8 שקל מחר", "אשלם 9 ₪ מחר", "I'll pay 8 shekels tomorrow"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason='NNNNNNNNNNNNNNNNNNNNNNN: «אשלם 8 ש"ח מחר» בלי partial_promise')
@pytest.mark.parametrize("text", CASES)
def test_single_digit_with_currency_is_partial(text):
    d = _d(text)
    assert "partial_promise" in d.tags, (d.intent, d.tags)


def test_control_ten():
    assert "partial_promise" in _d("אשלם 10 מחר").tags


def test_control_paid_eight():
    assert "partial" in _d('שילמתי 8 ש"ח').tags
