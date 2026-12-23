"""מבקר 768 · IIIIIIIIIIIIIIIIIIII 🟠: «can I pay later?» ⇒ HOW_TO_PAY — נשלח קישור תשלום, בלי השהיה.

בקשת-דחייה בלי מועד נקראת כשאלת «איך משלמים»: «can I pay later?», «can I pay you later?» ⇒ HOW_TO_PAY + Stop.NONE,
התשובה האוטומטית «אפשר לשלם (1,200 ₪) בקישור המאובטח: https://pay…», ולבעלים «שאל/ה איך משלמים — נשלח קישור תשלום».
הלקוח/ה ביקש/ה **זמן**, וקיבל/ה קישור; התזכורות ממשיכות. מקבילות עם מועד («can I pay tomorrow?», «can I pay next week?»,
«אפשר לשלם מחר?») ⇒ PROMISE + PAUSE; «is it ok if I pay later?» / «may I pay later?» ⇒ UNKNOWN (כרטיס, בלי קישור).
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

LATER = ["can I pay later?", "can I pay you later?"]
CONTROLS = ["can I pay tomorrow?", "can I pay next week?", "אפשר לשלם מחר?"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="IIIIIIIIIIIIIIIIIIII: «can I pay later?» ⇒ HOW_TO_PAY + קישור")
@pytest.mark.parametrize("text", LATER)
def test_pay_later_not_how_to_pay(text):
    d = _d(text)
    assert d.intent is not Intent.HOW_TO_PAY and "https://" not in (d.reply or ""), (d.intent, d.reply)


@pytest.mark.parametrize("text", CONTROLS)
def test_control_dated_deferral_is_promise(text):
    assert _d(text).intent is Intent.PROMISE


def test_control_real_how_to_pay():
    assert _d("how do I pay?").intent is Intent.HOW_TO_PAY
