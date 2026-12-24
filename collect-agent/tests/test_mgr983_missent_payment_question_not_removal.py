"""מנהל 983 · שארית 982 (ה) 🔴 · משפט 24.12 §10 — שאלה / שלילה / ספק על תשלום ליעד שגוי אינם «מספר שגוי».

לפני: «did the payment go to the wrong address?», «I did not send the check to the wrong address»,
«maybe the check went to the wrong address?» ⇒ WRONG_PERSON + Stop.PERMANENT — הטלפון של חייב/ת שמדבר/ת על
התשלום שלו/ה נמחק והוא/היא מוסר/ת מהגבייה.
אחרי: UNKNOWN עם `missent_payment_unclear` — כרטיס ❓ לבעל העסק, בלי הסרה, בלי השהיה ובלי מענה אוטומטי.
ננעל שלא השתנה: הודעות שאינן פסוקית תשלום («you have the wrong address», «did this message go to the wrong
person?», «the reminder about my payment went to the wrong address») ⇒ WRONG_PERSON; טענה חיובית ⇒ מסלול 982.
"""
import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx

TAG = "missent_payment_unclear"


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", [
    "did the payment go to the wrong address?",
    "did my check go to the wrong address?",
    "has the payment gone to the wrong address?",
    "did I send the payment to the wrong address?",
    "did the money go to the wrong person?",
    "could the check have gone to the wrong address?",
    "is it possible the payment went to the wrong address?",
    "maybe the check went to the wrong address?",
    "what if the payment went to the wrong address?",
    "can you check if my payment went to the wrong address?",
    "did the payment go to the wrong address or not?",
    "I did not send the check to the wrong address",
    "I didn't send the payment to the wrong address",
    "I never sent the money to the wrong person",
    "the payment did not go to the wrong address",
    "the payment didn't go to the wrong person",
    "I hope the payment didn't go to the wrong address",
])
def test_question_or_negation_about_missent_payment_is_owner_card_not_removal(text):
    d = _d(text)
    assert d.intent is Intent.UNKNOWN and d.stop is Stop.NONE and TAG in d.tags, (d.intent, d.stop, d.tags)
    assert d.reply is None and not d.auto_send and d.pause_until is None
    assert d.tags.count("en_free_text") == 1 and "paid_wrong_account" not in d.tags
    assert "לא הוסר/ה" in d.owner_summary and text[:20] in d.owner_summary


@pytest.mark.parametrize("text", [
    "wrong address",
    "you have the wrong address",
    "this message went to the wrong person",
    "did this message go to the wrong person?",
    "you sent this to the wrong person",
    "did you go to the wrong address?",
    "the reminder about my payment went to the wrong address",
    "this is the wrong address, I never paid you anything",
    "did the payment go to the wrong address? this is not my number",
])
def test_not_a_payment_clause_stays_wrong_person(text):
    d = _d(text)
    assert d.intent is Intent.WRONG_PERSON and d.stop is Stop.PERMANENT and TAG not in d.tags, (d.intent, d.stop)


@pytest.mark.parametrize("text", ["I sent the check to the wrong address", "the payment went to the wrong address",
                                  "the money went to the wrong person"])
def test_positive_claim_keeps_982_route(text):
    d = _d(text)
    assert d.intent is Intent.PAID_CLAIM and d.stop is Stop.PAUSE
    assert "paid_wrong_account" in d.tags and TAG not in d.tags


def test_explicit_optout_after_negation_is_optout():
    d = _d("I didn't send the check to the wrong address, stop contacting me")
    assert d.intent is Intent.OPT_OUT and d.stop is Stop.PERMANENT and d.tags.count("en_free_text") == 1


def test_document_question_stays_address_update():
    d = _d("did you send the invoice to the wrong address?")
    assert "address_update" in d.tags and TAG not in d.tags and d.stop is Stop.NONE


@pytest.mark.parametrize("text", ["did the payment go to the wrong address?",
                                  "I did not send the check to the wrong address"])
def test_end_to_end_debtor_keeps_phone_and_is_not_opted_out(svc, text):
    svc.sync()
    svc.inbound("sms", "050-1234567", text)
    c = svc.db.one("SELECT phone, opted_out FROM customers WHERE id=1")
    assert c["phone"] and not c["opted_out"]
