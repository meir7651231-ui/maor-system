"""מבקר 818 · GGGGGGGGGGGGGGGGGGGGGG 🟠: הכחשת-סירוב + שאלה על מועד ⇒ 🔴 DISPUTE (התרעת-שווא).

998/999 תיקנו «I never said I won't pay, give me until Friday» / «…, I'll pay Friday» ⇒ PROMISE 13.11. אבל כשהמועד
מנוסח כשאלה — «I never said I won't pay, is Friday ok?» / «…, can I pay Friday?» / «never said i won't pay, friday ok?»
או ההכחשה רטורית — «who said I won't pay? I'll pay Friday» — ⇒ DISPUTE «חולק/ת על החוב». קיים לפני 28d425b9 (מנהל 999).
בקרות: «I never said I won't pay, I'll pay Friday» ⇒ PROMISE 13.11; «can I pay Friday?» לא DISPUTE.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

CASES = ["I never said I won't pay, is Friday ok?", "I never said I won't pay, can I pay Friday?",
         "never said i won't pay, friday ok?", "who said I won't pay? I'll pay Friday"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", CASES)
def test_negated_refusal_question_not_dispute(text):
    d = _d(text)
    assert d.intent is not Intent.DISPUTE, (d.intent, d.tags)


def test_control_promise():
    assert str(_d("I never said I won't pay, I'll pay Friday").promise_date) == "2026-11-13"


def test_control_question_not_dispute():
    assert _d("can I pay Friday?").intent is not Intent.DISPUTE


# מנהל 1002 — התיקון: שאלת מועד אחרי ההכחשה ⇒ לא מחלוקת; כל שאלה אחרת / גוף שלישי / «?» על ההכחשה עצמה ⇒ ללא שינוי.
@pytest.mark.parametrize("text", ["I never said I won't pay, can I pay Friday?",
                                  "who said I won't pay? I'll pay Friday"])
def test_date_is_recorded(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and str(d.promise_date) == "2026-11-13"


@pytest.mark.parametrize("text", [
    "I never said I won't pay, why do you keep texting me?", "I never said I won't pay, is the invoice even correct?",
    "I never said I won't pay, did I?", "I never said I won't pay?", "who said I won't pay? the invoice is wrong",
    "she never said she won't pay, is Friday ok?",
])
def test_other_questions_unchanged(text):
    assert _d(text).intent is Intent.DISPUTE


@pytest.mark.parametrize("text", ["לא אמרתי שלא אשלם, אפשר ביום שישי?", "לא אמרתי שלא אשלם, יום שישי בסדר?",
                                  "לא אמרתי שלא אשלם, אפשר לשלם ביום שישי?"])
def test_hebrew_date_question_not_dispute(text):
    assert _d(text).intent is not Intent.DISPUTE


@pytest.mark.parametrize("text", ["לא אמרתי שלא אשלם, למה אתם ממשיכים לשלוח?",
                                  "לא אמרתי שלא אשלם, החשבונית נכונה בכלל?"])
def test_hebrew_other_questions_unchanged(text):
    assert _d(text).intent is Intent.DISPUTE
