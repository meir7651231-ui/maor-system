"""מבקר 829 · RRRRRRRRRRRRRRRRRRRRRR 🟠: הבטחה במטבע זר ⇒ PROMISE רגיל, בלי סימון מטבע וכאילו כל החוב בשקלים.

«אשלם 300 דולר מחר» / «I'll pay $300 tomorrow» / «אשלם 300 יורו מחר» / «אשלם 1200 דולר מחר» ⇒ PROMISE בלי תג —
לבעלים «התחייב/ה לשלם עד 9.11», בלי לציין שהסכום במטבע אחר (ובלי partial ל-300). המקבילה בתשלום שבוצע תקינה:
«שילמתי 300 דולר» ⇒ PAID_CLAIM paid_foreign_currency («💱 … לא בוצעה המרה»).
בקרות: «שילמתי 300 דולר» ⇒ paid_foreign_currency; «אשלם 300 מחר» ⇒ partial_promise.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

CASES = ["אשלם 300 דולר מחר", "I'll pay $300 tomorrow", "אשלם 300 יורו מחר", "אשלם 1200 דולר מחר"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="RRRRRRRRRRRRRRRRRRRRRR: «אשלם 300 דולר מחר» בלי סימון מטבע")
@pytest.mark.parametrize("text", CASES)
def test_foreign_currency_promise_flagged(text):
    d = _d(text)
    assert any("currency" in t for t in d.tags) or "💱" in d.owner_summary, (d.intent, d.tags)


def test_control_paid_foreign():
    assert "paid_foreign_currency" in _d("שילמתי 300 דולר").tags


def test_control_shekel_partial():
    assert "partial_promise" in _d("אשלם 300 מחר").tags
