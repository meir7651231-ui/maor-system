"""מבקר 803 · RRRRRRRRRRRRRRRRRRRRR 🔴: רגרסיה מ-a81c6408 (מנהל 982) — «אני לא דנה» + «לכתובת שגויה» ⇒ PAID_CLAIM.

982 תיקן את 797 («I sent the check to the wrong address» ⇒ PAID_CLAIM paid_wrong_account במקום «מספר שגוי»), אבל
הכלל גובר גם כשהכותב/ת אומר/ת במפורש שאינו/ה החייב/ת: «I sent the check to the wrong address, I am not Dana» /
«I'm not Dana, I sent the check to the wrong address» ⇒ PAID_CLAIM + PAUSE (לפני: WRONG_PERSON + PERMANENT) — הגבייה
תחזור אל אדם זר אחרי ההשהיה (פרטיות + הטרדה). כך גם (קיים לפני) «I never heard of Dana, I sent the money to the
wrong person». בקרות: «I am not Dana» / «I am not Dana. The payment went to the wrong address» ⇒ WRONG_PERSON;
«I sent the check to the wrong address» ⇒ PAID_CLAIM (תיקון 797 נשמר).
"""
import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx

NOT_ME = ["I sent the check to the wrong address, I am not Dana", "I'm not Dana, I sent the check to the wrong address",
          "I never heard of Dana, I sent the money to the wrong person"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="RRRRRRRRRRRRRRRRRRRRR: «I'm not Dana + wrong address» ⇒ PAID_CLAIM")
@pytest.mark.parametrize("text", NOT_ME)
def test_not_debtor_is_wrong_person(text):
    d = _d(text)
    assert d.intent is Intent.WRONG_PERSON and d.stop is Stop.PERMANENT, (d.intent, d.stop)


@pytest.mark.parametrize("text", ["I am not Dana", "I am not Dana. The payment went to the wrong address"])
def test_control_wrong_person(text):
    assert _d(text).intent is Intent.WRONG_PERSON


def test_control_missent_payment_paid_claim():
    assert _d("I sent the check to the wrong address").intent is Intent.PAID_CLAIM
