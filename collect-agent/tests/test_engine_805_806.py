"""גבי מנוע 24.12 · מבקר 805 🔴 + 806 (היום 8.11.2026; חוב 1,200 ₪).
805: קרוב/ה שמזדהה / משלם/ת בשם החייב/ת («I'm not Dana, I'm her son, …») ⇒ לא WRONG_PERSON + הסרה:
השהיה + kin_answering + 👪 בכרטיס (גם כששער 862 כתב אותו מחדש).
זר («I'm not Dana, I sent the check…») ו«…, wrong number» ⇒ WRONG_PERSON.
806: «הכסף הלך על X» / «לא נשאר לי כלום» / «in the red» ⇒ קושי (השהיה).
כסף לחשבון אחר / «nothing left to say» ⇒ לא."""
import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


KIN = ["I'm not Dana, I'm her son, I sent the check to the wrong address", "I'm not Dana, I'm her son",
       "I am not Dana but I'm paying for her", "אני לא דנה, אני הבעל שלה ושלחתי את הצ'ק לכתובת הלא נכונה"]


@pytest.mark.parametrize("text", KIN)
def test_805_kin_paused_not_removed(text):
    d = _d(text)
    assert d.intent is not Intent.WRONG_PERSON and d.stop is Stop.PAUSE and not d.reply
    assert d.tags.count("kin_answering") == 1 and d.owner_summary.startswith("👪")


@pytest.mark.parametrize("text", ["I'm not Dana, I sent the check to the wrong address", "I'm not Dana, wrong number",
                                  "I'm not Dana, I'm her son, wrong number", "I'm not Dana"])
def test_805_stranger_stays_wrong_person(text):
    assert _d(text).intent is Intent.WRONG_PERSON


def test_805_end_to_end_kin_not_opted_out(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", KIN[0])
    c = svc.db.one("SELECT phone, opted_out FROM customers WHERE id=1")
    assert c["phone"] and not c["opted_out"]


HARD = ["הכסף הלך על שכר דירה", "the money went to rent", "אני על אפס", "I'm in the red", "לא נשאר לי שקל",
        "כל הכסף הלך על תרופות, אשלם ב-10"]


@pytest.mark.parametrize("text", HARD)
def test_806_hardship(text):
    d = _d(text)
    assert d.intent is Intent.CANT_PAY and d.stop is Stop.PAUSE


@pytest.mark.parametrize("text", ["the money went to your account", "הכסף הלך אליכם", "I have nothing left to say",
                                  "לא נשאר לי כלום להגיד"])
def test_806_controls(text):
    assert _d(text).intent is not Intent.CANT_PAY
