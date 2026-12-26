"""מבקר 839 · CCCCCCCCCCCCCCCCCCCCCCC 🟠: הבטחה באחוזים ⇒ PROMISE בלי partial (כאילו הכול) — המקבילה בתשלום כבר מזוהה.

«אשלם 50% מחר» / «אשלם חמישים אחוז מחר» / «אשלם 25% ביום שישי» / «I'll pay 50% tomorrow» / «I'll pay 25 percent on
Friday» / «אשלם 10 אחוז מחר» / «אשלם 50 אחוז מהחוב מחר» ⇒ PROMISE בלי partial — לבעלים «התחייב/ה לשלם עד 9.11» כאילו כל
ה-1,200 ₪. המקבילה בתשלום שבוצע תקינה: «שילמתי 50%» / «שילמתי חמישים אחוז» ⇒ PAID_CLAIM partial + percent_claim. ושברים
בהבטחה כבר תקינים מאז 10bc8b6f (1024): «אשלם רבע מחר» ⇒ partial 300.
בקרות: «שילמתי 50%» ⇒ percent_claim; «אשלם רבע מחר» ⇒ partial; «אשלם 100% מחר» בלי partial.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

CASES = ["אשלם 50% מחר", "אשלם חמישים אחוז מחר", "I'll pay 50% tomorrow", "אשלם 25% ביום שישי"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="CCCCCCCCCCCCCCCCCCCCCCC: «אשלם 50% מחר» בלי partial_promise")
@pytest.mark.parametrize("text", CASES)
def test_percent_promise_is_partial(text):
    d = _d(text)
    assert "partial_promise" in d.tags, (d.intent, d.tags)


def test_control_paid_percent():
    assert "percent_claim" in _d("שילמתי 50%").tags


def test_control_quarter():
    assert "partial_promise" in _d("אשלם רבע מחר").tags


def test_control_full_percent():
    assert "partial_promise" not in _d("אשלם 100% מחר").tags
