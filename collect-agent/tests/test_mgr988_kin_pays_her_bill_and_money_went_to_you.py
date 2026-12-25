"""מנהל 988 (QA44 · סט #44):
K3 🔴 — «this isn't Ronit, it's her brother, I'm paying her bill» ⇒ היה WRONG_PERSON + הסרה לצמיתות של מי שמשלם/ת את
החוב. «paying her bill / debt / invoice», «משלם את החשבון / החוב שלה» הם אותה הצהרה כמו «paying for her» (986) ⇒
השהיה + כרטיס 👪, בלי תשובה אוטומטית ובלי הסרה.
בקרה 🟠 — «הכסף הלך אליכם אתמול בהעברה» ⇒ היה «לא זיהיתי» (התזכורות ממשיכות); עכשיו טענת תשלום + השהיה, כמו
«הכסף הגיע אליכם אתמול» (975)."""
import pytest

from app.conversation import KIN_PAYER_TAG_986, PAID_WRONG_ACCOUNT_TAG, Intent, Stop, respond
from evals.harness import build_ctx


def _d(text, name="רונית לוי"):
    return respond(text, build_ctx({"total": 120000, "name": name}))


KIN_PAYS = ["this isn't Ronit, it's her brother, I'm paying her bill",
            "I'm not Ronit, I'm her brother, I'm paying her bill",
            "I'm not Ronit, I'm her brother, I'm paying her debt",
            "I am not Ronit, I am her mother and I am paying off her balance",
            "I'm not Ronit, I'm paying her invoice",
            "אני לא רונית, אני אח שלה, אני משלם את החשבון שלה",
            "אני לא רונית, אני אח שלה ואני משלם את החוב שלה",
            "אני לא רונית, אני משלמת את החשבונית שלה"]


@pytest.mark.parametrize("text", KIN_PAYS)
def test_payer_of_her_bill_is_not_removed(text):
    d = _d(text)
    assert d.intent is not Intent.WRONG_PERSON and d.stop is Stop.PAUSE, (d.intent, d.stop)
    assert d.reply is None and d.auto_send is False
    assert "kin_answering" in d.tags and KIN_PAYER_TAG_986 in d.tags
    assert "לא הוסר/ה" in d.owner_summary and d.owner_actions


def test_promise_to_pay_her_bill_keeps_the_promise():
    d = _d("this isn't Ronit, it's her brother, I'll pay her bill tomorrow")
    assert d.intent is Intent.PROMISE and d.stop is Stop.PAUSE and KIN_PAYER_TAG_986 in d.tags


STILL_WRONG_PERSON = ["this isn't Ronit, it's her brother",
                      "I'm not Ronit and I don't know her",
                      "I'm not Ronit, I'm paying her bill?",
                      "I'm not Ronit, I'm her brother, who is paying her bill?",
                      "I'm not Ronit, I'm her brother, she is paying her bill",
                      "I'm not Ronit, I'm her brother, stop texting me, I'm paying her bill"]


@pytest.mark.parametrize("text", STILL_WRONG_PERSON)
def test_denial_without_own_payment_statement_unchanged(text):
    d = _d(text)
    assert d.intent is Intent.WRONG_PERSON and d.stop is Stop.PERMANENT, (d.intent, d.stop)


@pytest.mark.parametrize("text", ["this isn't Ronit, I'm not paying her bill",
                                  "I'm not Ronit, why am I paying her bill?"])
def test_refusal_to_pay_her_bill_is_not_a_kin_payer(text):
    d = _d(text)
    assert KIN_PAYER_TAG_986 not in d.tags and d.intent is Intent.DISPUTE


def test_declared_kin_refusal_is_kin_card_not_dispute_989():
    # מנהל 989 (מבקר 807): עם קרבה מוצהרת («I'm her brother») הסירוב הוא של הקרוב/ה, לא מחלוקת של החייב/ת —
    # היה ננעל כאן כ-DISPUTE (988); עדיין לא «משלם/ת בשבילה».
    d = _d("I'm not Ronit, I'm her brother, I'm not paying her bill")
    assert KIN_PAYER_TAG_986 not in d.tags and d.intent is Intent.UNKNOWN and d.stop is Stop.PAUSE
    assert "kin_refuses_debt" in d.tags


@pytest.mark.parametrize("text", ["I'm paying her bill", "אני משלם את החוב שלה"])
def test_statement_alone_without_denial_unchanged(text):
    d = _d(text)
    assert d.intent is Intent.UNKNOWN and d.stop is Stop.NONE and KIN_PAYER_TAG_986 not in d.tags


MONEY_WENT_TO_YOU = ["הכסף הלך אליכם אתמול בהעברה", "הכסף הלך אליכם אתמול",
                     "הכסף עבר אליכם אתמול בהעברה בנקאית", "ההעברה יצאה אליכם אתמול",
                     "התשלום עבר לחשבון שלכם", "הצ'ק נשלח אליכם בשבוע שעבר", "הכסף כבר הועבר לכם"]


@pytest.mark.parametrize("text", MONEY_WENT_TO_YOU)
def test_money_went_to_you_is_paid_claim(text):
    d = _d(text)
    assert d.intent is Intent.PAID_CLAIM and d.stop is Stop.PAUSE, (d.intent, d.stop)
    assert PAID_WRONG_ACCOUNT_TAG not in d.tags


@pytest.mark.parametrize("text", ["הכסף לא הלך אליכם", "הכסף הלך אליכם?", "הכסף הלך לכם?",
                                  "אם הכסף הלך אליכם אז סגרנו", "ההעברה יוצאת אליכם מחר",
                                  "החשבונית נשלחה אליכם", "הכסף שלכם הלך אליכם"])
def test_negation_question_condition_future_not_paid_claim(text):
    assert _d(text).intent is not Intent.PAID_CLAIM


def test_wrong_account_still_wins_over_went_to_you():
    d = _d("הכסף הלך לחשבון של מישהו אחר")
    assert d.intent is Intent.PAID_CLAIM and PAID_WRONG_ACCOUNT_TAG in d.tags
