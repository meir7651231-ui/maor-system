"""מבקר 844 · HHHHHHHHHHHHHHHHHHHHHHH 🟡: שארית 56facd47 (1029) — הבטחה במכפיל ⇒ בלי אזהרת מעל-היתרה.

1029 תיקן «אשלם 150% מחר» ⇒ ⚠️ promise_over_balance 1,800 (תקין). ובתשלום שבוצע «שילמתי כפול» / «I paid double» ⇒
overpaid_claim (תקין). אבל בהבטחה: «אשלם כפול מחר» / «אשלם פי 2 מחר» / «I'll pay double tomorrow» /
«I'll pay twice the amount tomorrow» / «אשלם כפול מהחוב ביום שישי» ⇒ PROMISE רגיל — 2,400 ₪ על חוב של 1,200 נבלע בלי
אזהרה. וגם «שילמתי פי 2» ⇒ PAID_CLAIM בלי overpaid_claim (מול «שילמתי כפול» ⇒ overpaid).
בקרות: «אשלם 150% מחר» ⇒ promise_over_balance; «שילמתי כפול» ⇒ overpaid_claim; «אשלם מחר» בלי promise_over_balance.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

CASES = ["אשלם כפול מחר", "אשלם פי 2 מחר", "I'll pay double tomorrow", "אשלם כפול מהחוב ביום שישי"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="HHHHHHHHHHHHHHHHHHHHHHH: «אשלם כפול מחר» בלי promise_over_balance")
@pytest.mark.parametrize("text", CASES)
def test_multiplier_promise_warns(text):
    d = _d(text)
    assert "promise_over_balance" in d.tags, (d.intent, d.tags)


def test_control_percent():
    assert "promise_over_balance" in _d("אשלם 150% מחר").tags


def test_control_paid_double():
    assert "overpaid_claim" in _d("שילמתי כפול").tags


def test_control_plain():
    assert "promise_over_balance" not in _d("אשלם מחר").tags
