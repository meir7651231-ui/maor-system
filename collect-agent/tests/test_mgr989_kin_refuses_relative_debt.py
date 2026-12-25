"""מנהל 989 (מבקר 807 · VVVVVVVVVVVVVVVVVVVVV 🟠): קרוב/ה שמסרב/ת לשלם חוב של אחר/ת אינו/ה «החייב/ת חולק/ת על החוב».

לפני: «I'm not Dana, I'm her son, I won't pay her debts» ⇒ DISPUTE דחוף, «🔴 דנה כהן חולק/ת על החוב» — דנה לא חלקה על
כלום. אחרי: רצפת «קרוב/ה עונה» (762) — UNKNOWN + השהיה + כרטיס רגיל 👪 + תג `kin_refuses_debt`, בלי תשובה אוטומטית
ובלי הסרה. רק כשההודעה כולה הכחשת זהות / הצהרת קרבה / סירוב; כל טענה נוספת משאירה מחלוקת.
"""
import pytest

from app.conversation import KIN_REFUSES_TAG_989, Escalation, Intent, Stop, respond
from evals.harness import build_ctx

KIN_REFUSES = [
    "I'm not Dana, I'm her son, I won't pay her debts",
    "I'm not Dana, I'm her son, it's not my debt",
    "I'm not Dana, I'm her daughter, I'm not paying",
    "Dana is my mother, I won't pay her debts",
    "I'm her son, I won't pay her debts",
    "This is Dana's son, I'm not paying for her",
    "I'm her husband and I won't pay her debts",
    "אני הבן של דנה, לא אשלם את החוב שלה",
    "אני הבת של דנה, זה לא החוב שלי",
    "דנה היא אמא שלי, אני לא אשלם את החוב שלה",
]

# טענה נוספת בהודעה / בלי הצהרת קרבה ⇒ מחלוקת כמו קודם
STILL_DISPUTE = [
    "I won't pay",
    "I won't pay her debts",
    "it's not my debt",
    "לא אשלם בכלל",
    "לא אשלם את החוב שלה",
    "I'm her son, I won't pay her debts, she never ordered anything",
    "I'm her son, I won't pay, the amount is wrong",
    "I'm her son, she won't pay this",
    "I'm her son, I won't pay until you fix it",
    "אני הבן של דנה, לא אשלם את החוב שלה כי הסכום לא נכון",
]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", KIN_REFUSES)
def test_kin_refusal_is_kin_card_not_dispute(text):
    d = _d(text)
    assert d.intent is Intent.UNKNOWN, (d.intent, d.tags)
    assert Intent.DISPUTE not in d.all_intents
    assert d.stop is Stop.PAUSE                      # לא הסרה — אולי מספר משותף של המשפחה
    assert d.reply is None and d.auto_send is False  # אפס גילוי חוב לצד שלישי
    assert d.escalate is Escalation.NORMAL
    assert {"kin_answering", KIN_REFUSES_TAG_989} <= set(d.tags)
    assert "חולק/ת על החוב" not in d.owner_summary
    assert "👪" in d.owner_summary and "דנה כהן" in d.owner_summary


@pytest.mark.parametrize("text", STILL_DISPUTE)
def test_other_claim_or_no_kin_stays_dispute(text):
    d = _d(text)
    assert d.intent is Intent.DISPUTE, (d.intent, d.tags)
    assert KIN_REFUSES_TAG_989 not in d.tags


@pytest.mark.parametrize("text,intent,stop", [
    ("I'm her son, I won't pay her debts, stop texting me", Intent.OPT_OUT, Stop.PERMANENT),
    ("I'm her son, I won't pay her debts, I'll see you in court", Intent.LEGAL, Stop.PAUSE),
    ("אני לא דנה, אני הבן שלה, אשלם מחר", Intent.PROMISE, Stop.PAUSE),
    ("אני לא דנה, אני הבן שלה, אני לא משלם את החובות שלה", Intent.WRONG_PERSON, Stop.PERMANENT),
    ("I'm her son", Intent.UNKNOWN, Stop.PAUSE),
])
def test_locked_unchanged(text, intent, stop):
    d = _d(text)
    assert (d.intent, d.stop) == (intent, stop), (d.intent, d.stop, d.tags)
    assert KIN_REFUSES_TAG_989 not in d.tags


def test_question_is_not_a_refusal():
    d = _d("I'm her son, why won't I pay her debts?")
    assert KIN_REFUSES_TAG_989 not in d.tags
