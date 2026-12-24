"""מנהל 986 (מבקר 805 🔴 · רגרסיה מ-984): מי שמכחיש/ה שהוא/היא החייב/ת בשמו/ה אבל מזדהה כקרוב/ה או כותב/ת שהוא/היא
משלם/ת בשבילו/ה — ומודיע/ה על תשלום — לא מוסר/ת לצמיתות: ההמשך קובע (טענת תשלום / הבטחה), השהיה + כרטיס, בלי
תשובה אוטומטית (אפס גילוי חוב לצד שלישי). הבאג: «I'm not Dana, I'm her son, I sent the check to the wrong address» ⇒
WRONG_PERSON + PERMANENT — החוב נמחק מול מי שמשלם/ת אותו."""
import pytest

from app.conversation import KIN_PAYER_TAG_986, PAID_WRONG_ACCOUNT_TAG, Intent, Stop, respond
from evals.harness import build_ctx


def _d(text, name="דנה כהן"):
    return respond(text, build_ctx({"total": 120000, "name": name}))


PAID = ["I'm not Dana, I'm her son, I sent the check to the wrong address",
        "I'm not Dana, I'm her daughter, the check was sent to the wrong address",
        "אני לא דנה, אני הבעל שלה ושלחתי את הצ'ק לכתובת הלא נכונה",
        "אני לא דנה, אני הבעל שלה, שילמתי", "I'm not Dana, I'm her husband, I paid",
        "I am not Dana. I'm her mother, I paid yesterday"]
PROMISE = ["I'm not Dana, I'm her husband, I'll pay tomorrow", "I am not Dana, I'm her sister, I will pay tomorrow"]
ON_BEHALF = ["I am not Dana but I'm paying for her", "I am not Dana, I'm paying for her tomorrow",
             "אני לא דנה, אני משלמת בשבילה", "I'm not Dana, I am paying on behalf of her"]


def _floor(d):
    assert d.intent is not Intent.WRONG_PERSON and d.stop is Stop.PAUSE, (d.intent, d.stop)
    assert d.reply is None and d.auto_send is False
    assert "kin_answering" in d.tags and KIN_PAYER_TAG_986 in d.tags
    assert "לא הוסר/ה" in d.owner_summary and d.owner_actions


@pytest.mark.parametrize("text", PAID)
def test_kin_who_paid_is_paid_claim_not_removed(text):
    d = _d(text)
    assert d.intent is Intent.PAID_CLAIM
    _floor(d)


def test_kin_missent_keeps_wrong_account_tag():
    assert PAID_WRONG_ACCOUNT_TAG in _d(PAID[0]).tags


@pytest.mark.parametrize("text", PROMISE)
def test_kin_who_will_pay_is_promise_not_removed(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE
    _floor(d)


@pytest.mark.parametrize("text", ON_BEHALF)
def test_on_behalf_payer_paused_with_card(text):
    d = _d(text)
    _floor(d)
    assert "משלם/ת בשבילו/ה" in d.owner_summary


# ננעל שלא השתנה: אדם זר / בלי תשלום / בקשת הסרה / עו״ד ⇒ «מספר שגוי» + הסרה
@pytest.mark.parametrize("text", [
    "I'm not Dana, I sent the check to the wrong address",            # 803
    "I never heard of Dana, I sent the money to the wrong person",    # 803
    "I'm not Dana, I paid", "I'm not Dana, I'll pay tomorrow", "אני לא דנה, שילמתי",
    "I'm not Dana, I'm her son", "אני לא דנה, אני הבן שלה", "אני לא דנה, אני הבת שלה — מה החוב?",   # 421
    "I'm not Dana, I'm her ex-husband, stop texting me", "I'm not Dana, I'm her son, I paid, stop texting me",
    "I'm not Dana, I don't know her, I'm not her husband", "I am not Dana, I'm her lawyer",
    "I'm not Dana Cohen, I'm Dana Levi, I paid already"])
def test_stranger_or_no_payment_stays_wrong_person(text):
    d = _d(text)
    assert d.intent is Intent.WRONG_PERSON and d.stop is Stop.PERMANENT, (d.intent, d.stop)
    assert KIN_PAYER_TAG_986 not in d.tags


@pytest.mark.parametrize("text", [
    "I'm her husband, I'll pay tomorrow", "I'm her son, I sent the check to the wrong address",
    "אני לא דנה, אני הבן שלה, אשלם מחר", "I'm paying for her", "שילמתי", "I paid"])
def test_already_handled_untouched(text):
    assert KIN_PAYER_TAG_986 not in _d(text).tags


def test_no_customer_name_untouched():
    d = respond("I'm not Dana, I'm her son, I paid", build_ctx({"total": 120000, "name": ""}))
    assert KIN_PAYER_TAG_986 not in d.tags
