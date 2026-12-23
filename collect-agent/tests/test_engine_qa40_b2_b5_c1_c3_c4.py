"""גבי מנוע 23.12 · QA #40 — 5 הכשלים שנותרו (B2/B5/C1/C3/C4) + וריאציות ובקרות. חוב 1,200 ₪.
B2 נמען בין הפועל לסכום («שילמתי במזומן לשליח 450») · B5 «paid the whole thing twice» ⇒ overpaid_claim ·
C1 «נשארה לי יתרה של 300» ⇒ טענת יתרה (953) · C3/C4 «כל הסכום מלבד 100», «all except 250» ⇒ יתרה מוצהרת."""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


# מנהל 961 (מיזוג): כלל B2 של הענף הזה (נמען בלי אמצעי תשלום — «שילמתי לשליח 450», «I paid the courier 450») לא מוזג:
# הוא המציא סכומים («שילמתי במזומן לשליח 45» ⇒ 45 ₪, «I paid the driver 15.12» ⇒ 15.12 ₪, «I paid your rep 4417» ⇒ עודף)
# ושבר את «שילמתי בצ'ק לשליח 450 והוא חזר». B2 נשאר לפי מנהל 960 — אמצעי תשלום + נמען
# (`tests/test_mgr960_qa40_b2_c1.py`).
@pytest.mark.parametrize(("text", "agorot"), [("שילמתי במזומן לשליח 450", 45000),
                                              ("I paid cash to the courier 450", 45000)])
def test_b2_method_and_recipient_before_amount(text, agorot):
    d = _d(text)
    assert d.intent is Intent.PAID_CLAIM and d.paid_agorot == agorot and "partial" in d.tags, (text, d.tags)


@pytest.mark.parametrize("text", ["שילמתי לשליח 450", "שילמתי לטכנאי 300", "I paid the driver 15.12",
                                  "I paid your rep 4417", "I paid the teacher 3"])
def test_b2_recipient_without_method_no_invented_amount(text):
    d = _d(text)
    assert d.intent is Intent.PAID_CLAIM and d.paid_agorot is None and "overpaid_claim" not in d.tags, (text, d.tags)


@pytest.mark.parametrize("text", ["I accidentally paid the whole thing twice", "I paid the full amount twice",
                                  "שילמתי בטעות את כל הסכום פעמיים"])
def test_b5_whole_twice_overpaid(text):
    d = _d(text)
    assert "overpaid_claim" in d.tags and "partial" not in d.tags, d.tags


def test_b5_control_amount_twice_equals_debt_is_full():
    assert "overpaid_claim" not in _d("I paid 600 twice").tags


@pytest.mark.parametrize("text", ["נשארה לי יתרה של 300", "נשאר לי לשלם 300", "נותרה לנו יתרת חוב של 250",
                                  "my remaining balance is 300"])
def test_c1_balance_claim(text):
    d = _d(text)
    assert d.intent is Intent.PAID_CLAIM and "partial" in d.tags and d.reply is None, (text, d.tags)
    assert "1,200 ₪. התזכורות הושהו" not in d.owner_summary


@pytest.mark.parametrize("text", ["נשארה לי יתרה של 300 בחשבון", "נשארה לי יתרה של 300?"])
def test_c1_controls(text):
    assert _d(text).intent is not Intent.PAID_CLAIM, text


@pytest.mark.parametrize(("text", "paid"), [("שילמתי את כל הסכום מלבד 100", "1,100"), ("paid all except 250", "950"),
                                            ("I paid the whole amount except 200", "1,000"),
                                            ("שילמתי את כל החוב חוץ מ-300", "900")])
def test_c3_c4_all_except(text, paid):
    d = _d(text)
    assert "partial" in d.tags and paid in d.owner_summary, (text, d.owner_summary)
