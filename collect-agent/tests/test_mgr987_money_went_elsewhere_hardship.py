"""מנהל 987 · מבקר 806 🟠 (UUUUUUUUUUUUUUUUUUUUU): מצוקה בצורת «הכסף הלך על X» / «לא נשאר לי כלום» /
«I spent everything» / «I'm in the red» נקראה «לא זיהיתי» + Stop.NONE — התזכורות המשיכו לאדם במצוקה.
עכשיו CANT_PAY (השהיה + כרטיס). משפט 24.12 §12: הכסף הלך על **בריאות** ⇒ דרגה 2, מסלול «מצב רגיש» (דחוף, טיוטה בלי
קישור ובלי סכום, בלי ער״ן אוטומטי); «שכר דירה» / «לא נשאר לי כלום» ⇒ דרגה 3, cant_pay רגיל.
"""
import pytest

from app.conversation import CRISIS_TAG, Escalation, Intent, Stop, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


HARDSHIP = [
    "כל הכסף הלך על תרופות", "הכסף הלך על שכר דירה", "המשכורת שלי הלכה על חובות", "אחרי שכר הדירה לא נשאר לי כלום",
    "אני על אפס", "all my money went to the hospital", "the money went to rent", "my salary goes to rent",
    "I spent everything on medical bills", "after rent I have nothing left", "I'm in the red", "we are deep in the red",
]


@pytest.mark.parametrize("text", HARDSHIP)
def test_money_went_elsewhere_is_hardship(text):
    d = _d(text)
    assert d.intent is Intent.CANT_PAY and d.stop is Stop.PAUSE, (d.intent, d.stop)


@pytest.mark.parametrize("text", [
    "הכסף לא הלך על שכר דירה", "הכסף הלך על מה?", "לא נשאר לי כלום לשלם", "I have nothing left to pay",
    "I'm not in the red",
])
def test_locked_not_hardship(text):
    d = _d(text)
    assert d.intent is Intent.UNKNOWN and d.stop is Stop.NONE, (d.intent, d.stop)


@pytest.mark.parametrize("text", [
    "הכסף הלך לחשבון של מישהו אחר", "the money went to the wrong account", "my money went to the wrong account",
    "the payment went to the wrong account", "my money went to you yesterday", "I paid, I have nothing left to pay",
])
def test_locked_payment_as_subject_stays_paid_claim(text):
    assert _d(text).intent is Intent.PAID_CLAIM


@pytest.mark.parametrize("text,intent", [
    ("all my money went to rent, how can I pay in installments?", Intent.PLAN_REQUEST),
    ("I spent everything on your product and it broke", Intent.CANT_PAY),
])
def test_locked_mixed(text, intent):
    assert _d(text).intent is intent


@pytest.mark.parametrize("a,b", [("כל הכסף הלך על תרופות, אשלם בחודש הבא", "אין לי כסף החודש, אשלם בחודש הבא"),
                                 ("I have nothing left, I'll pay next month", "I am broke, I will pay next month")])
def test_same_ruling_as_existing_hardship_with_promise(a, b):
    da, db = _d(a), _d(b)
    assert (da.intent, da.stop, da.secondary) == (db.intent, db.stop, db.secondary)


TIER2 = ["כל הכסף הלך על תרופות", "המשכורת שלי הולכת לטיפולים", "כל הכסף הולך לתרופות", "הוצאתי הכול על טיפולים",
         "all my money went to the hospital", "I spent everything on medical bills", "all my money goes to medication",
         "my salary went on my son's surgery and treatments"]
TIER3 = ["הכסף הלך על שכר דירה", "אחרי שכר הדירה לא נשאר לי כלום", "אני על אפס", "the money went to rent",
         "after rent I have nothing left", "I'm in the red"]


@pytest.mark.parametrize("text", TIER2)
def test_tier2_medical_spend_is_sensitive_path(text):
    d = _d(text)
    assert d.intent is Intent.CANT_PAY and d.stop is Stop.PAUSE and d.escalate is Escalation.URGENT, (d.intent, d.tags)
    assert "sensitive" in d.tags and CRISIS_TAG not in d.tags and d.auto_send is False
    assert "₪" not in (d.reply or "") and "http" not in (d.reply or "")


@pytest.mark.parametrize("text", TIER3)
def test_tier3_budget_priority_is_plain_cant_pay(text):
    d = _d(text)
    assert d.intent is Intent.CANT_PAY and "sensitive" not in d.tags and CRISIS_TAG not in d.tags


@pytest.mark.parametrize("text", [
    "I can't pay, waiting for treatment of my request", "אין לי כסף, מחכה לטיפול בבקשה שלי",
    "I can't pay, I already complained to the doctor's office about the bill"])
def test_locked_treatment_word_alone_is_not_medical_spend(text):
    d = _d(text)
    assert "sensitive" not in d.tags


# QA44 (סט #44): אותה משפחה בניסוחים אחרים — נמדדה 1/8 אחרי התיקון הראשון של 987, ואז הורחב הכלל
@pytest.mark.parametrize("text", [
    "הכסף נגמר על הגן והאוכל", "החשבון שלי על אפס עד העשירי", "אחרי החשמל והמים לא נשארה לי אגורה",
    "every shekel went on fixing my car", "after the medical bills there's nothing left", "my account is overdrawn",
    "I'm scraping by until payday", "we live paycheck to paycheck", "I can't make ends meet",
])
def test_qa44_hardship_variants(text):
    d = _d(text)
    assert d.intent is Intent.CANT_PAY and d.stop is Stop.PAUSE and CRISIS_TAG not in d.tags, (d.intent, d.stop)


@pytest.mark.parametrize("text", ["כל המשכורת הלכה על הטיפולים של אבא", "after the medical bills there's nothing left"])
def test_qa44_medical_variants_are_tier2(text):
    d = _d(text)
    assert d.intent is Intent.CANT_PAY and "sensitive" in d.tags and "₪" not in (d.reply or "")


@pytest.mark.parametrize("text", ["הכסף לא נגמר", "there's nothing left to pay", "my account is not overdrawn",
                                  "I'm not overdrawn", "every shekel went to you already"])
def test_qa44_locked_not_hardship(text):
    assert _d(text).intent is not Intent.CANT_PAY


def test_qa44_locked_paid_everything():
    assert _d("I paid everything, there's nothing left").intent is Intent.PAID_CLAIM
