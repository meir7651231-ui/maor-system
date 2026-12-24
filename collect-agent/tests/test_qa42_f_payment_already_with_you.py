"""QA42 (F, מבקר 794, BACKLOG) — «התשלום כבר אצלכם» ⇒ טענת תשלום + השהיה, בלי הבטחה.

ארבעת הצירופים של הפריט כבר נסגרו במנהל 975 (נעולים כאן כרגרסיה). נשארו:
- צורות אנגליות שלא נתפסו ⇒ «לא ברור» בלי השהיה, והתזכורות המשיכו אל מי שאומר/ת ששילם/ה: «you already have my payment»,
  «the payment reached your account», «the money is already in your account», «the cheque got to you yesterday».
- «התשלום כבר אצלכם בחשבון» ⇒ טענת תשלום אבל עם PROMISE משני (בגלל «אצלכם בחשבון») — הצהרה שהכסף הגיע איננה הבטחה.
לא נתפס: שלילה, שאלה, תנאי, עתיד. הבטחה אמיתית בהמשך ההודעה נשארת.
"""
import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


PAID = ["ההמחאה כבר אצלכם", "you've already received my payment", "the cheque reached you yesterday",
        "התשלום כבר אצלכם בחשבון", "you already have my payment", "the payment reached your account",
        "the money reached your account yesterday", "the money is already in your account",
        "the payment is already in your bank account", "the cheque got to you yesterday"]


@pytest.mark.parametrize("text", PAID)
def test_already_with_you_is_paid_claim_with_pause(text):
    d = _d(text)
    assert d.intent is Intent.PAID_CLAIM and d.stop is Stop.PAUSE and d.pause_until, (d.intent, d.stop)
    assert Intent.PROMISE not in d.secondary and d.promise_date is None, d.secondary
    assert "עד איזה תאריך" not in (d.reply or "")


@pytest.mark.parametrize("text", ["did the payment reach your account?", "the payment hasn't reached your account",
                                  "the payment will reach your account tomorrow", "is the money in your account?",
                                  "the money isn't in your account"])
def test_negation_question_future_not_paid_claim(text):
    assert _d(text).intent is not Intent.PAID_CLAIM


@pytest.mark.parametrize("text", ["הכסף כבר אצלכם בחשבון ואת השאר אשלם מחר",
                                  "הכסף כבר אצלכם בחשבון, אשלם את השאר ביום ראשון"])
def test_real_promise_later_in_message_is_kept(text):
    d = _d(text)
    assert d.intent is Intent.PAID_CLAIM and Intent.PROMISE in d.secondary, d.secondary
