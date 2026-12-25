"""מנהל 1002 · שארית 1001 🔴 (⚖️ משפט 25.12 §13 חידוד 2): מחלה קשה שהמנוע לא זיהה כרגיש בכלל.

לפני: «אני על דיאליזה» / «I'm terminally ill» לבדן ⇒ unknown; עם מועד («…, אשלם מחר») ⇒ PROMISE + תזכורת ביום
ש«הובטח» לאדם במחלה קשה. אחרי (`_SEVERE_ILL_1002`): cant_pay + sensitive, בלי מועד, גם כשיש הבטחה באותה הודעה.
ננעל שלא השתנה: «sick / ill» כללי באנגלית + מועד ⇒ PROMISE (§13 חידוד 3); «sick of…» אינו מחלה.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

SEVERE_ALONE = [
    "אני על דיאליזה", "אני בדיאליזה", "אני חולת כליות", "אני חולת לב", "עברתי אירוע מוחי", "היה לי התקף לב",
    "אני מרותקת למיטה", "I'm on dialysis", "I'm terminally ill", "I have a terminal illness", "I'm very sick",
    "I'm chronically ill", "I'm seriously ill", "I'm bedridden", "I had a stroke", "I had a heart attack",
    "I have kidney failure", "I'm in hospice",
]
SEVERE_WITH_DATE = [
    "אני על דיאליזה, אשלם מחר", "אני בדיאליזה אבל אשלם מחר", "אני חולת כליות, אשלם מחר",
    "עברתי אירוע מוחי, אשלם ביום שישי", "I'm on dialysis but I'll pay Friday", "I'm terminally ill, I'll pay Friday",
    "I'm very sick, I'll pay Friday", "I'm chronically ill, I'll pay Friday", "I'm bedridden, I'll pay Friday",
    "I had a stroke, I'll pay Friday", "my wife is seriously ill, I'll pay Friday",
]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", SEVERE_ALONE + SEVERE_WITH_DATE)
def test_severe_illness_is_sensitive_hold(text):
    d = _d(text)
    assert d.intent is Intent.CANT_PAY, (d.intent, d.tags)
    assert "sensitive" in d.tags
    assert d.promise_date is None


@pytest.mark.parametrize("text", SEVERE_WITH_DATE)
def test_reply_does_not_confirm_a_date(text):
    reply = _d(text).reply or ""
    assert "רשמנו" not in reply and "noted" not in reply.lower()


@pytest.mark.parametrize("text", ["I'm sick, I'll pay Friday", "my son is sick, I'll pay Friday",
                                  "אני חולה, אשלם ביום שישי", "הבן שלי חולה, אשלם ביום שישי"])
def test_general_sick_with_date_still_promise(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and str(d.promise_date) == "2026-11-13"


@pytest.mark.parametrize("text", ["I'm so sick of your messages", "I'm really sick of this",
                                  "I'm so sick and tired of these texts", "what a stroke of luck, I'll pay Friday"])
def test_sick_of_is_not_illness(text):
    assert "sensitive" not in _d(text).tags


# היו דוגמאות ל«משפט שלא זוהה» (607 / 815 / 818: כרטיס רגיל + טיוטת קישור). עכשיו הגילוי מזוהה ⇒ חזק יותר:
# רגיש + דחוף + השהיה, שאלת התשלום משנית, שום דבר לא יוצא לבד.
@pytest.mark.parametrize("text", ["אני בדיאליזה. כמה אני חייבת?", "אני בדיאליזה. איך משלמים?",
                                  "אני בדיאליזה; איך משלמים?", "אני בדיאליזה, כמה אני חייבת?",
                                  "I'm on dialysis. how do I pay?"])
def test_disclosure_with_balance_question_is_sensitive_urgent(text):
    from app.conversation import Escalation, Stop
    d = _d(text)
    assert d.intent is Intent.CANT_PAY and "sensitive" in d.tags and Intent.HOW_TO_PAY in d.secondary
    assert d.escalate is Escalation.URGENT and d.stop is Stop.PAUSE and not d.auto_send
