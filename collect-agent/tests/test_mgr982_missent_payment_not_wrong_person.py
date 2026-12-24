"""מנהל 982 · מבקר 797 (LLLLLLLLLLLLLLLLLLLLL 🔴) · משפט 24.12 §10 — תשלום שנשלח לכתובת / לאדם שגוי אינו «מספר שגוי».

לפני: «I sent the check to the wrong address», «I mailed the payment to the wrong address»,
«the payment went to the wrong address», «the money went to the wrong person» ⇒ WRONG_PERSON + Stop.PERMANENT —
הטלפון של החייב/ת נמחק והוא/היא מוסר/ת מהגבייה, אף שבדיוק הודה/תה בחוב.
אחרי: מסלול §6 («לחשבון הלא נכון») — PAID_CLAIM עם `paid_wrong_account`,
השהיה + כרטיס, בלי מענה אוטומטי. עם המשך אחר בהודעה («…, I'll send a new one tomorrow») — ההמשך קובע.
ננעל שלא השתנה: «wrong address», «you have the wrong address», «this message went to the wrong person» — לא תשלום
⇒ WRONG_PERSON. «you sent the invoice to the wrong address» ⇒ ✏️ address_update (גבי מנוע, משפט 24.12 §10).
"""
import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx

TAG = "paid_wrong_account"


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", [
    "I sent the check to the wrong address",
    "I mailed the payment to the wrong address",
    "I mailed it to the wrong address by mistake",
    "We've already posted the cheque to the wrong address",
    "the payment went to the wrong address",
    "the check already arrived at the wrong address",
    "the money went to the wrong person",
    "the payment was mailed to the wrong address by mistake",
    "sorry, the cheque was posted to the wrong address by mistake",
])
def test_missent_payment_is_paused_claim_not_removal(text):
    d = _d(text)
    assert d.intent is Intent.PAID_CLAIM and d.stop is Stop.PAUSE and TAG in d.tags, (d.intent, d.stop, d.tags)
    assert d.reply is None and not d.auto_send, "בלי מענה אוטומטי — הכסף לא הגיע לעסק"


@pytest.mark.parametrize("text,intent", [
    ("the check went to the wrong address, I'll send a new one tomorrow", Intent.PROMISE),
    ("the payment went to the wrong address, can I pay in installments?", Intent.PLAN_REQUEST),
])
def test_missent_then_more_follows_the_rest(text, intent):
    d = _d(text)
    assert d.intent is intent and d.stop is not Stop.PERMANENT and TAG in d.tags, (d.intent, d.stop, d.tags)
    assert d.tags.count("en_free_text") == 1 and not d.auto_send
    assert "נשלח לכתובת / לנמען שגוי" in d.owner_summary and "wrong address" in d.owner_summary


def test_missent_then_explicit_optout_is_optout_not_wrong_person():
    d = _d("I mailed the check to the wrong address, stop contacting me")
    assert d.intent is Intent.OPT_OUT and d.stop is Stop.PERMANENT and d.tags.count("en_free_text") == 1


@pytest.mark.parametrize("text", [
    "wrong address",
    "you have the wrong address",
    "this message went to the wrong person",
    "you sent this to the wrong person",
    "the reminder about my payment went to the wrong address",
    "this is the wrong address, I never paid you anything",
    "הגעתם לכתובת הלא נכונה",
])
def test_not_a_payment_stays_wrong_person(text):
    d = _d(text)
    assert d.intent is Intent.WRONG_PERSON and d.stop is Stop.PERMANENT, (d.intent, d.stop)


DOC_WRONG_ADDRESS = ["you sent the invoice to the wrong address", "you mailed the bill to the wrong address",
                     "your letter arrived at the wrong address"]


@pytest.mark.parametrize("text", DOC_WRONG_ADDRESS)
def test_document_to_wrong_address_is_address_update_not_removal(text):
    """משפט 24.12 §10 (גבי מנוע, מוזג במקביל): מסמך לכתובת שגויה ⇒ ✏️ עדכון כתובת — לא הסרה ולא טענת תשלום."""
    d = _d(text)
    assert d.intent is not Intent.WRONG_PERSON and d.stop is Stop.NONE, (d.intent, d.stop)
    assert "address_update" in d.tags and TAG not in d.tags


@pytest.mark.parametrize("text", ["I sent the money to the wrong person",
                                  "I transferred to the wrong account by mistake", "העברתי לחשבון הלא נכון"])
def test_existing_wrong_account_unchanged(text):
    d = _d(text)
    assert d.intent is Intent.PAID_CLAIM and TAG in d.tags


def test_end_to_end_debtor_keeps_phone_and_is_not_opted_out(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "the payment went to the wrong address")
    c = svc.db.one("SELECT phone, opted_out FROM customers WHERE id=1")
    assert c["phone"] and not c["opted_out"]
