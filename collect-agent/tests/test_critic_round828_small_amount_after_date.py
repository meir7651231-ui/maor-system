"""מבקר 828 · QQQQQQQQQQQQQQQQQQQQQQ 🟠: שארית 5dc0b33d (מנהל 1011) — סכום קטן אחרי המועד ⇒ בלי partial_promise.

1011 תיקן «אשלם לך מחר 300» ⇒ partial. אבל מתחת ל-100: «אשלם לך מחר 50» / «אעביר לך מחר 50» / «אשלם לך מחר 99» ⇒
PROMISE בלי partial — לבעלים «התחייב/ה לשלם» כאילו את כל ה-1,200; גם עם מטבע מפורש: «אשלם לך מחר 50 שקל». ו-«אשלח לך
מחר 80» ⇒ UNKNOWN. כשהסכום לפני המועד — תקין: «אשלם לך 50 מחר» / «אעביר לך את ה-50 ביום שישי» ⇒ partial.
בקרות: «אשלם לך 50 מחר» / «אשלם לך מחר 100» ⇒ partial; «אשלם לך מחר 1,200» בלי partial.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

CASES = ["אשלם לך מחר 50", "אעביר לך מחר 50", "אשלם לך מחר 50 שקל", "אשלח לך מחר 80"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="QQQQQQQQQQQQQQQQQQQQQQ: «אשלם לך מחר 50» בלי partial_promise")
@pytest.mark.parametrize("text", CASES)
def test_small_amount_after_date_is_partial(text):
    d = _d(text)
    assert "partial_promise" in d.tags, (d.intent, d.tags)


@pytest.mark.parametrize("text", ["אשלם לך 50 מחר", "אשלם לך מחר 100"])
def test_control_partial(text):
    assert "partial_promise" in _d(text).tags


def test_control_full_not_partial():
    assert "partial_promise" not in _d("אשלם לך מחר 1,200").tags
