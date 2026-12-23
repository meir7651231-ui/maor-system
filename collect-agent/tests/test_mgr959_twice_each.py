"""מנהל 959 (מבקר 779): «פעמיים, כל פעם X» / «twice, X each» ⇒ 2 × X — חלקי / מלא / יתר לפי החוב.

לא «תשלום כפול שדורש החזר».

הבאג: הסכום שאחרי הפסיק לא נקשר ל«פעמיים» ⇒ לקוח/ה ששילם/ה 800 מתוך 1,200 סומן/ה `overpaid_claim` בלי סכום,
ולבעל העסק נכתב «ייתכן תשלום כפול שדורש החזר».
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text, total=120000):
    return respond(text, build_ctx({"total": total, "name": "דנה כהן"}))


PARTIAL = [("I paid twice, 400 each", 80000), ("I paid twice, 300 each time", 60000),
           ("I paid twice, each time 400", 80000), ("I paid two times, 400 each", 80000),
           ("שילמתי פעמיים, כל פעם 400", 80000), ("שילמתי פעמיים, 400 כל פעם", 80000),
           ("שילמתי פעמיים כל פעם 400 ש\"ח", 80000), ("העברתי פעמיים, כל פעם 1,000", 200000)]


@pytest.mark.parametrize(("text", "agorot"), PARTIAL)
def test_twice_each_is_product(text, agorot):
    d = _d(text, 120000 if agorot < 120000 else 500000)
    assert d.intent == Intent.PAID_CLAIM and "partial" in d.tags and "overpaid_claim" not in d.tags
    assert d.paid_agorot == agorot
    assert "החזר" not in d.owner_summary


def test_product_equal_to_debt_is_plain_full_payment():
    d = _d("שילמתי פעמיים, כל פעם 600")
    assert d.paid_agorot == 120000 and "overpaid_claim" not in d.tags and "partial" not in d.tags


def test_product_above_debt_is_overpaid_with_amount():
    d = _d("שילמתי פעמיים, כל פעם 700")
    assert d.paid_agorot == 140000 and "overpaid_claim" in d.tags


# במכוון לא השתנה: בלי סכום, בקשת החזר מפורשת, כישלון, אחוזים, סכום זעיר ⇒ האות של 842 («שילם/ה פעמיים») נשאר
UNCHANGED_842 = ["שילמתי פעמיים", "I paid twice", "I paid twice, 400 each, please refund one",
                 "שילמתי פעמיים, כל פעם 400, תחזירו לי אחד", "שילמתי פעמיים, כל פעם 400 וחזר",
                 "I paid twice, 400 each but both bounced", "שילמתי פעמיים, כל פעם 50%",
                 "שילמתי פעמיים, כל פעם 5"]


@pytest.mark.parametrize("text", UNCHANGED_842)
def test_unchanged_double_payment_signal(text):
    d = _d(text)
    assert "overpaid_claim" in d.tags and d.paid_agorot != 80000


@pytest.mark.parametrize(("text", "intent"), [("אשלם פעמיים, כל פעם 400", Intent.PROMISE),
                                               ("חויבתי פעמיים, כל פעם 400", Intent.DISPUTE)])
def test_not_a_payment_claim(text, intent):
    d = _d(text)
    assert d.intent == intent and d.paid_agorot is None


def test_negated_is_not_a_payment():
    d = _d("לא שילמתי פעמיים, כל פעם 400")
    assert d.intent != Intent.PAID_CLAIM and d.paid_agorot is None
