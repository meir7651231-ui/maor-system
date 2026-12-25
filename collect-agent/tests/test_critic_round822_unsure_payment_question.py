"""מבקר 822 · KKKKKKKKKKKKKKKKKKKKKK 🟠: ספק מפורש על תשלום («…? לא זוכרת») ⇒ PAID_CLAIM «טוען/ת ששילם/ה 1,200 ₪».

«העברתי לך את הכסף? לא זוכרת» / «שילמתי לך את הכסף? לא זוכרת» — ומאז 5282e50c (מנהל 1004, תיקון 820) גם
«שלחתי לך את הכסף? לא זוכרת» (לפני 1004 ⇒ UNKNOWN) — ⇒ PAID_CLAIM: לבעלים נכתב «טוען/ת ששילם/ה 1,200 ₪» על מי שאמר/ה
שאינו/ה זוכר/ת. «שילמתי? לא זוכרת» / «did I send you the money? I don't remember» ⇒ UNKNOWN (תקין).
בקרות: «שלחתי לך 1200 אתמול» ⇒ PAID_CLAIM; «שילמתי? לא זוכרת» לא PAID_CLAIM.
"""
import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx

UNSURE = ["העברתי לך את הכסף? לא זוכרת", "שלחתי לך את הכסף? לא זוכרת", "שילמתי לך את הכסף? לא זוכרת",
          "העברתי לך את הכסף? לא בטוחה", "העברנו לך את הכסף? אנחנו לא זוכרים", "העברתי לך את הכסף? אין לי מושג.",
          "I sent you the money? I don't remember", "I sent you the money? Not sure."]
# מנהל 1006: ננעל שלא השתנה — הספק אינו על עצם התשלום / יש טענה מוצקה ⇒ נשאר PAID_CLAIM + השהיה.
STILL_CLAIM = ["העברתי לך את הכסף, לא זוכרת מתי", "העברתי לך את הכסף? לא זוכרת מתי", "העברתי לך את הכסף? בטח שהעברתי",
               "שילמתי אתמול. העברתי לך את הכסף? לא זוכרת", "למה אתם שולחים לי? שילמתי", "העברתי לך את הכסף"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", UNSURE)
def test_unsure_payment_not_paid_claim(text):
    d = _d(text)
    assert d.intent is not Intent.PAID_CLAIM, (d.intent, d.tags)


def test_control_sent_paid_claim():
    assert _d("שלחתי לך 1200 אתמול").intent is Intent.PAID_CLAIM


def test_control_short_unsure_not_claim():
    assert _d("שילמתי? לא זוכרת").intent is not Intent.PAID_CLAIM


@pytest.mark.parametrize("text", UNSURE)
def test_unsure_payment_is_unknown_no_pause(text):
    d = _d(text)
    assert d.intent is Intent.UNKNOWN and d.stop is Stop.NONE, (d.intent, d.stop)
    assert "טוען" not in (d.owner_summary or "")


@pytest.mark.parametrize("text", STILL_CLAIM)
def test_firm_claim_unchanged(text):
    d = _d(text)
    assert d.intent is Intent.PAID_CLAIM and d.stop is Stop.PAUSE, (d.intent, d.stop)
