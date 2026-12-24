"""מבקר 807 · VVVVVVVVVVVVVVVVVVVVV 🟠: קרוב/ת-משפחה שמסרב/ת לשלם חוב של אחר/ת ⇒ DISPUTE «חולק/ת על החוב».

«I'm not Dana, I'm her son, I won't pay her debts» / «…I'm her daughter, I'm not paying» / «…I'm her son, it's not my
debt» / «Dana is my mother, I won't pay her debts» / «אני הבן של דנה, לא אשלם את החוב שלה» ⇒ DISPUTE + PAUSE — לבעלים
נכתב «🔴 דנה כהן חולק/ת על החוב», אבל דנה לא חלקה על כלום: מישהו אחר אמר שאינו חב בחובה. אחרי ההשהיה הגבייה חוזרת אל
הבן/הבת. במקביל «אני לא דנה, אני הבן שלה, אני לא משלם את החובות שלה» ⇒ WRONG_PERSON (אי-עקביות). קיים לפני 57be06cd.
בקרות: «לא אשלם בכלל» / «I won't pay» (החייב/ת עצמו/ה) ⇒ DISPUTE; «אני לא דנה, אני הבן שלה, אשלם מחר» ⇒ PROMISE.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

KIN_REFUSE = ["I'm not Dana, I'm her son, I won't pay her debts", "I'm not Dana, I'm her son, it's not my debt",
              "Dana is my mother, I won't pay her debts", "אני הבן של דנה, לא אשלם את החוב שלה"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="VVVVVVVVVVVVVVVVVVVVV: «I'm her son, I won't pay her debts» ⇒ DISPUTE")
@pytest.mark.parametrize("text", KIN_REFUSE)
def test_kin_refusal_not_debtor_dispute(text):
    d = _d(text)
    assert d.intent is not Intent.DISPUTE, (d.intent, d.tags)


@pytest.mark.parametrize("text", ["לא אשלם בכלל", "I won't pay"])
def test_control_debtor_dispute(text):
    assert _d(text).intent is Intent.DISPUTE


def test_control_kin_promise():
    assert _d("אני לא דנה, אני הבן שלה, אשלם מחר").intent is Intent.PROMISE
