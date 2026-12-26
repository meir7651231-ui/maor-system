"""מבקר 853 · QQQQQQQQQQQQQQQQQQQQQQQ 🟠: משך בלי «בעוד / תוך» («48 שעות אחרי», «10 ימים אחרי») ⇒ נקרא כסכום ב-₪.

«אשלם 48 שעות אחרי המשכורת» / «I'll pay 48 hours after payday» ⇒ partial_promise «ישלם/תשלם 48 ₪ (היתרה
1,152 ₪ נשארת פתוחה)»; «אשלם 10 ימים אחרי המשכורת» ⇒ «10 ₪»; «אשלם 24 שעות אחרי שאקבל משכורת» ⇒ «24 ₪»; «אשלם 48 שעות
מהיום» ⇒ «48 ₪» בלי תאריך — הבעלים רואה הבטחה לתשלום זעום שלא נאמרה, והמשך נעלם. מנגד «אשלם 3 ימים אחרי המשכורת» /
«2 ימים אחרי החג» ⇒ vague בלי סכום (תקין, ספרה חד-ספרתית); «אשלם 5 ימים מהיום» ⇒ 13.11 (תקין).
בקרות: «אשלם 3 ימים אחרי המשכורת» בלי partial; «אשלם 5 ימים מהיום» ⇒ 13.11.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

CASES = ["אשלם 48 שעות אחרי המשכורת", "I'll pay 48 hours after payday", "אשלם 10 ימים אחרי המשכורת",
         "אשלם 48 שעות מהיום"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="QQQQQQQQQQQQQQQQQQQQQQQ: «48 שעות אחרי המשכורת» ⇒ 48 ₪")
@pytest.mark.parametrize("text", CASES)
def test_duration_not_amount(text):
    d = _d(text)
    assert "partial_promise" not in d.tags, (d.tags, d.owner_summary[:80])


def test_control_small_days():
    assert "partial_promise" not in _d("אשלם 3 ימים אחרי המשכורת").tags


def test_control_days_from_today():
    assert str(_d("אשלם 5 ימים מהיום").promise_date) == "2026-11-13"
