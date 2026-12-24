"""מבקר 797 · LLLLLLLLLLLLLLLLLLLLL 🔴: «I sent the check to the wrong address» ⇒ WRONG_PERSON + PERMANENT.

«wrong address» תופס את ההודעה כ«זה לא אני / מספר שגוי», גם כשהלקוח/ה מדבר/ת על **תשלום** שנשלח לכתובת שגויה:
«I sent the check to the wrong address», «I mailed the payment to the wrong address», «the payment went to the wrong
address», «the check already arrived at the wrong address» ⇒ WRONG_PERSON, Stop.PERMANENT — הגבייה נעצרת לצמיתות על
אדם שבדיוק הודה בחוב וניסה לשלם. כך גם «the money went to the wrong person». קיים לפני af520a9a (מנהל 975).
בקרות: «I sent the money to the wrong person» / «I transferred to the wrong account by mistake» ⇒
PAID_CLAIM (paid_wrong_account);
«you have the wrong address» / «wrong address» ⇒ WRONG_PERSON (תקין).
"""
import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx

MISSENT = ["I sent the check to the wrong address", "I mailed the payment to the wrong address",
           "the payment went to the wrong address", "the money went to the wrong person"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="LLLLLLLLLLLLLLLLLLLLL: «I sent the check to the wrong address» ⇒ WRONG_PERSON")
@pytest.mark.parametrize("text", MISSENT)
def test_missent_payment_not_wrong_person(text):
    d = _d(text)
    assert d.intent is not Intent.WRONG_PERSON and d.stop is not Stop.PERMANENT, (d.intent, d.stop)


@pytest.mark.parametrize("text", ["I sent the money to the wrong person",
                                  "I transferred to the wrong account by mistake"])
def test_control_missent_paid_claim(text):
    assert _d(text).intent is Intent.PAID_CLAIM


@pytest.mark.parametrize("text", ["you have the wrong address", "wrong address"])
def test_control_real_wrong_person(text):
    assert _d(text).intent is Intent.WRONG_PERSON
