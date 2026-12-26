"""מבקר 838 · BBBBBBBBBBBBBBBBBBBBBBB 🟠: שארית 319e0f13 (מנהל 1017) — שבר שאינו «חצי» בהבטחה ⇒ בלי partial.

1017 תיקן «אשלם חצי מחר» ⇒ partial 600 (תקין). אבל: «אשלם רבע מחר» / «אשלם שליש מחר» / «I'll pay a
quarter tomorrow» / «I'll pay a third tomorrow» / «אשלם רבע עכשיו והשאר ביום שישי» ⇒ PROMISE בלי
partial — לבעלים «התחייב/ה לשלם עד 9.11» כאילו כל ה-1,200. וגם סדר הפוך: «אשלם עכשיו חצי» ⇒ בלי partial (מול «אשלם מחר
חצי» ⇒ partial). המקבילה בתשלום שבוצע תקינה: «שילמתי רבע» / «שילמתי שליש» ⇒ PAID_CLAIM partial.
בקרות: «אשלם חצי מחר» / «אשלם מחר חצי» ⇒ partial; «שילמתי רבע» ⇒ partial.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

CASES = ["אשלם רבע מחר", "אשלם שליש מחר", "I'll pay a quarter tomorrow", "אשלם עכשיו חצי"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="BBBBBBBBBBBBBBBBBBBBBBB: «אשלם רבע מחר» בלי partial_promise")
@pytest.mark.parametrize("text", CASES)
def test_fraction_promise_is_partial(text):
    d = _d(text)
    assert "partial_promise" in d.tags, (d.intent, d.tags)


@pytest.mark.parametrize("text", ["אשלם חצי מחר", "אשלם מחר חצי"])
def test_control_half(text):
    assert "partial_promise" in _d(text).tags


def test_control_paid_quarter():
    assert "partial" in _d("שילמתי רבע").tags
