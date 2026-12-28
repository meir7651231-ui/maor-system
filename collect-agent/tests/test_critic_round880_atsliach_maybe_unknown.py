"""מבקר 880 · rrrrrrrrrrrrrrrrrrrrrrr 🟠: «לא אצליח לשלם השבוע, אולי בשבוע הבא» ⇒ UNKNOWN ❓.

תיקון 878 (7bfa2711): «לא אצליח לשלם השבוע, אשלם (300) בשבוע הבא» ⇒ PROMISE (תקין); «לא אצליח לשלם השבוע» לבד ⇒
CANT_PAY (תקין); «לא אוכל לשלם השבוע, אולי בשבוע הבא» ⇒ deferral_no_commitment (תקין). אבל עם «אצליח / נצליח» + «אולי»:
«לא אצליח לשלם השבוע, אולי בשבוע הבא» / «לא נצליח ..., אולי בשבוע הבא» / «לא אצליח לשלם היום, אולי מחר» / «לא אצליח לשלם
החודש, אולי בחודש הבא» ⇒ UNKNOWN «הודעה שלא זיהיתי» — הקושי וגם הדחייה נעלמים.
בקרות: «לא אוכל לשלם השבוע, אולי בשבוע הבא» ⇒ deferral; «לא אצליח לשלם השבוע» ⇒ CANT_PAY.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

CASES = ["לא אצליח לשלם השבוע, אולי בשבוע הבא", "לא נצליח לשלם השבוע, אולי בשבוע הבא",
         "לא אצליח לשלם היום, אולי מחר", "לא אצליח לשלם החודש, אולי בחודש הבא"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="rrrrrrrrrrrrrrrrrrrrrrr: «לא אצליח לשלם השבוע, אולי בשבוע הבא» ⇒ UNKNOWN")
@pytest.mark.parametrize("text", CASES)
def test_atsliach_maybe_recognized(text):
    d = _d(text)
    assert d.intent == Intent.CANT_PAY or "deferral_no_commitment" in d.tags, (d.intent, d.tags)


def test_control_deferral():
    assert "deferral_no_commitment" in _d("לא אוכל לשלם השבוע, אולי בשבוע הבא").tags


def test_control_cant_pay():
    assert _d("לא אצליח לשלם השבוע").intent == Intent.CANT_PAY
