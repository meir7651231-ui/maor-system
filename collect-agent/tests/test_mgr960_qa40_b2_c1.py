"""מנהל 960 (QA40 B2 + C1): אמצעי תשלום + נמען + סכום ⇒ חלקי · «נשארה לי יתרה של 300» ⇒ טענת יתרה.

B2: «שילמתי במזומן לשליח 450» (חוב 1,200) נרשם «טוען/ת ששילם/ה 1,200 ₪» — טענת-חלק כטענת-מלא.
C1: «נשארה לי יתרה של 300» הייתה «הודעה שלא זיהיתי».
"""
import pytest

from app.conversation import BALANCE_CLAIM_TAG, Intent, respond
from evals.harness import build_ctx


def _d(text, total=120000):
    return respond(text, build_ctx({"total": total, "name": "דנה כהן"}))


B2_PARTIAL = [("שילמתי במזומן לשליח 450", 45000), ("שילמתי לשליח במזומן 450", 45000),
              ("שילמתי בביט לדני 600", 60000), ("העברתי בביט למשרד שלכם 500", 50000),
              ("שילמתי במזומן לשליח שלכם 450", 45000), ("I paid cash to the courier 450", 45000),
              ("I paid in cash to your driver 450", 45000)]


@pytest.mark.parametrize(("text", "agorot"), B2_PARTIAL)
def test_method_plus_recipient_amount_is_partial(text, agorot):
    d = _d(text)
    assert d.intent == Intent.PAID_CLAIM and "partial" in d.tags
    assert d.paid_agorot == agorot
    assert "ששילם/ה 1,200 ₪" not in d.owner_summary


def test_amount_equal_to_debt_is_plain_full_payment():
    d = _d("שילמתי במזומן לשליח 1200")
    assert d.paid_agorot == 120000 and "partial" not in d.tags and "overpaid_claim" not in d.tags


def test_amount_above_debt_is_overpaid():
    d = _d("שילמתי במזומן לשליח 1500")
    assert d.paid_agorot == 150000 and "overpaid_claim" in d.tags


# במכוון לא השתנה: בלי אמצעי תשלום (ננעל ב-954), נמען שהוא מסמך / מקום, ספירה, תאריך, מטבע זר, סכום זעיר, צ'ק שחזר
B2_NO_AMOUNT = ["שילמתי לשליח 450", "שילמתי במזומן לחשבונית 4417", "שילמתי במזומן לדירה 12",
                "שילמתי במזומן לשליח 3 פעמים", "שילמתי במזומן לשליח 15.12", "שילמתי במזומן לשליח",
                "שילמתי במזומן לשליח 450 דולר", "שילמתי במזומן לשליח 45", "I paid cash to invoice 4417"]


@pytest.mark.parametrize("text", B2_NO_AMOUNT)
def test_no_amount_invented(text):
    d = _d(text)
    assert d.intent == Intent.PAID_CLAIM and d.paid_agorot is None and "partial" not in d.tags


def test_bounced_check_to_courier_not_partial_450():
    d = _d("שילמתי בצ'ק לשליח 450 והוא חזר")
    assert d.paid_agorot != 45000


@pytest.mark.parametrize(("text", "intent"), [("אשלם במזומן לשליח 450", Intent.PROMISE),
                                               ("לא שילמתי במזומן לשליח 450", Intent.UNKNOWN)])
def test_not_a_payment_claim(text, intent):
    d = _d(text)
    assert d.intent == intent and d.paid_agorot is None


C1_BALANCE = ["נשארה לי יתרה של 300", "נשארה יתרה של 300", "נותרה לי יתרה בסך 300 ₪", "נשארה לנו יתרה של 300 ש\"ח",
              "נשארה לי רק יתרה של 300", "נשארה לי יתרה של 300 לתשלום"]


@pytest.mark.parametrize("text", C1_BALANCE)
def test_balance_word_claim(text):
    d = _d(text)
    assert d.intent == Intent.PAID_CLAIM and BALANCE_CLAIM_TAG in d.tags and "partial" in d.tags
    assert d.paid_agorot is None and d.reply is None and not d.auto_send
    assert "300 ₪" in d.owner_summary and "900 ₪" in d.owner_summary


# שאלה, יתרה שאינה קטנה מהחוב, יתרת זכות, סכום זעיר ⇒ לא טענת יתרה
C1_NOT = ["נשארה לי יתרה של 300?", "נשארה לי יתרה של 1500", "נשארה לי יתרה של 1200", "נשארה לי יתרת זכות של 300",
          "נשארה לי יתרה של 5"]


@pytest.mark.parametrize("text", C1_NOT)
def test_not_balance_claim(text):
    assert BALANCE_CLAIM_TAG not in _d(text).tags
