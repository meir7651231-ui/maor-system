"""מבקר 822 · KKKKKKKKKKKKKKKKKKKKKK 🟠: ספק מפורש על תשלום («…? לא זוכרת») ⇒ PAID_CLAIM «טוען/ת ששילם/ה 1,200 ₪».

«העברתי לך את הכסף? לא זוכרת» / «שילמתי לך את הכסף? לא זוכרת» — ומאז 5282e50c (מנהל 1004, תיקון 820) גם
«שלחתי לך את הכסף? לא זוכרת» (לפני 1004 ⇒ UNKNOWN) — ⇒ PAID_CLAIM: לבעלים נכתב «טוען/ת ששילם/ה 1,200 ₪» על מי שאמר/ה
שאינו/ה זוכר/ת. «שילמתי? לא זוכרת» / «did I send you the money? I don't remember» ⇒ UNKNOWN (תקין).
בקרות: «שלחתי לך 1200 אתמול» ⇒ PAID_CLAIM; «שילמתי? לא זוכרת» לא PAID_CLAIM.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

UNSURE = ["העברתי לך את הכסף? לא זוכרת", "שלחתי לך את הכסף? לא זוכרת"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="KKKKKKKKKKKKKKKKKKKKKK: «העברתי לך את הכסף? לא זוכרת» ⇒ PAID_CLAIM")
@pytest.mark.parametrize("text", UNSURE)
def test_unsure_payment_not_paid_claim(text):
    d = _d(text)
    assert d.intent is not Intent.PAID_CLAIM, (d.intent, d.tags)


def test_control_sent_paid_claim():
    assert _d("שלחתי לך 1200 אתמול").intent is Intent.PAID_CLAIM


def test_control_short_unsure_not_claim():
    assert _d("שילמתי? לא זוכרת").intent is not Intent.PAID_CLAIM
