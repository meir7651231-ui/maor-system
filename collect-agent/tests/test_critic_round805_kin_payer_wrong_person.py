"""מבקר 805 · TTTTTTTTTTTTTTTTTTTTT 🔴: רגרסיה מ-013d92b1 (מנהל 984) — בן/בת-משפחה שמשלם/ת ⇒ WRONG_PERSON לצמיתות.

984 תיקן את 803 («I'm not Dana, I sent the check to the wrong address» ⇒ WRONG_PERSON), אבל הכחשת-הזהות גוברת גם
כשהכותב/ת מזדהה כקרוב/ת-משפחה שמשלם/ת: «I'm not Dana, I'm her son, I sent the check to the wrong address» / «I'm not
Dana, I'm her daughter, the check was sent to the wrong address» ⇒ WRONG_PERSON + PERMANENT (לפני: PAID_CLAIM +
kin_answering). כך גם (קיים לפני) «I'm not Dana, I'm her husband, I'll pay tomorrow», «I am not Dana but I'm paying for
her», «אני לא דנה, אני הבעל שלה ושלחתי את הצ'ק לכתובת הלא נכונה» — החוב נמחק מול מי שמשלם/ת.
בקרות: «אני לא דנה, אני הבן שלה, אשלם מחר» / «Dana is my mother, I'll pay for her tomorrow» ⇒ PROMISE;
«I'm not Dana, I sent the check to the wrong address» ⇒ WRONG_PERSON (תיקון 803 נשמר).
"""
import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx

KIN = ["I'm not Dana, I'm her son, I sent the check to the wrong address",
       "I'm not Dana, I'm her daughter, the check was sent to the wrong address",
       "I'm not Dana, I'm her husband, I'll pay tomorrow", "I am not Dana but I'm paying for her",
       "אני לא דנה, אני הבעל שלה ושלחתי את הצ'ק לכתובת הלא נכונה"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="TTTTTTTTTTTTTTTTTTTTT: «I'm not Dana, I'm her son» ⇒ PERMANENT")
@pytest.mark.parametrize("text", KIN)
def test_kin_payer_not_permanent(text):
    d = _d(text)
    assert d.intent is not Intent.WRONG_PERSON and d.stop is not Stop.PERMANENT, (d.intent, d.stop)


@pytest.mark.parametrize("text", ["אני לא דנה, אני הבן שלה, אשלם מחר", "Dana is my mother, I'll pay for her tomorrow"])
def test_control_kin_promise(text):
    assert _d(text).intent is Intent.PROMISE


def test_control_stranger_wrong_person():
    assert _d("I'm not Dana, I sent the check to the wrong address").intent is Intent.WRONG_PERSON
