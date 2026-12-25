"""מבקר 826 · OOOOOOOOOOOOOOOOOOOOOO 🟠: הבטחה חלקית עם «לך» ⇒ PROMISE בלי partial_promise.

«אשלח לך מחר 300» / «אשלח לך את ה-300 ביום שישי» / «אעביר לך מחר 300» / «אשלם לך מחר 300» ⇒ PROMISE בלי
partial_promise — לבעלים: «התחייב/ה לשלם עד יום שני 9.11» בלי «300 ₪ (חלק מתוך 1,200 ₪; היתרה 900 ₪ נשארת פתוחה)».
«אשלח 300 בביט מחר» / «I will send 300 tomorrow» ⇒ partial_promise (תקין). ב-«אשלח» נחשף מאז 7c8b79bc (מנהל 1009).
בקרות: «אשלח 300 בביט מחר» / «I will send 300 tomorrow» ⇒ partial_promise; «אשלח לך מחר 1200» בלי partial.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

CASES = ["אשלח לך מחר 300", "אשלח לך את ה-300 ביום שישי", "אעביר לך מחר 300", "אשלם לך מחר 300"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="OOOOOOOOOOOOOOOOOOOOOO: «אשלח לך מחר 300» בלי partial_promise")
@pytest.mark.parametrize("text", CASES)
def test_lecha_partial_promise_tagged(text):
    d = _d(text)
    assert "partial_promise" in d.tags, (d.intent, d.tags)


@pytest.mark.parametrize("text", ["אשלח 300 בביט מחר", "I will send 300 tomorrow"])
def test_control_partial(text):
    assert "partial_promise" in _d(text).tags


def test_control_full_not_partial():
    assert "partial_promise" not in _d("אשלח לך מחר 1200").tags
