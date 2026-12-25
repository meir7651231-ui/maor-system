"""מבקר 813 · BBBBBBBBBBBBBBBBBBBBBB 🟠: שארית d3292518 (מנהל 993) — מחלת-קרוב + הבטחה — רק «אבל», בלי סרטן.

993 תיקן «my grandmother has dementia but I'll pay Friday» / «אמא שלי בבית אבות אבל אשלם ביום שישי» ⇒ PROMISE 13.11
(kin_illness_then_promise), אבל: בפסיק/נקודה — «my mother has dementia, I'll pay Friday» / «my mother is in a nursing
home, I'll pay Friday» / «אמא שלי בבית אבות, אשלם ביום שישי» ⇒ CANT_PAY + השהיה 30 יום (עד 8.12), ההבטחה אבדה; ולסרטן
גם עם «אבל» — «my mother has cancer but I'll pay Friday» / «אמא שלי חולה בסרטן אבל אשלם ביום שישי» ⇒ CANT_PAY.
(הערה: «she doesn't have cancer» / «היא לא חולה בסרטן» ⇒ sensitive — שלילה לא מטופלת לסרטן.)
בקרות: «…dementia but I'll pay Friday» ⇒ 13.11; «she has Alzheimer's» ⇒ sensitive.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

CASES = ["my mother has dementia, I'll pay Friday", "אמא שלי בבית אבות, אשלם ביום שישי",
         "my mother has cancer but I'll pay Friday", "אמא שלי חולה בסרטן אבל אשלם ביום שישי"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="BBBBBBBBBBBBBBBBBBBBBB: «my mother has dementia, I'll pay Friday» ⇒ אבד")
@pytest.mark.parametrize("text", CASES)
def test_kin_illness_promise_keeps_date(text):
    d = _d(text)
    assert str(d.promise_date) == "2026-11-13", (d.intent, d.promise_date, d.pause_until)


def test_control_but_form():
    assert str(_d("my grandmother has dementia but I'll pay Friday").promise_date) == "2026-11-13"


def test_control_sensitive():
    assert "sensitive" in _d("she has Alzheimer's").tags
