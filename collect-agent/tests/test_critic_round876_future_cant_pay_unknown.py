"""מבקר 876 · nnnnnnnnnnnnnnnnnnnnnnn 🟠: אי-יכולת בעתיד («לא אוכל / לא נוכל / לא אצליח לשלם החודש») ⇒ UNKNOWN ❓.

«אני לא יכול לשלם החודש» / «לא יכול לשלם עכשיו» / «אנחנו לא יכולים לשלם כרגע» / «we cannot pay right now» ⇒ CANT_PAY
(כרטיס קושי + טיוטת פריסה, תקין). אבל אותו קושי בעתיד: «לא אוכל לשלם החודש» / «לא נוכל לשלם החודש» / «לא אצליח לשלם
השבוע» / «לא אוכל לשלם בזמן» ⇒ UNKNOWN «הודעה שלא זיהיתי» — בלי כרטיס קושי ובלי הצעת פריסה. (תיקון 1067 הסיר את
«נוכל»=קללה, אך לא זיהה את הקושי.)
בקרות: «אני לא יכול לשלם החודש» ⇒ CANT_PAY; «אין לנו כסף לשלם» ⇒ CANT_PAY.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

CASES = ["לא אוכל לשלם החודש", "לא נוכל לשלם החודש", "לא אצליח לשלם השבוע", "לא אוכל לשלם בזמן"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="nnnnnnnnnnnnnnnnnnnnnnn: «לא אוכל לשלם החודש» ⇒ UNKNOWN")
@pytest.mark.parametrize("text", CASES)
def test_future_cant_pay(text):
    d = _d(text)
    assert d.intent == Intent.CANT_PAY, (d.intent, d.tags)


@pytest.mark.parametrize("text", ["אני לא יכול לשלם החודש", "אין לנו כסף לשלם"])
def test_control(text):
    assert _d(text).intent == Intent.CANT_PAY
