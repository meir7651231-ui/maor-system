"""מנהל 958 (מבקר 778 · SSSSSSSSSSSSSSSSSSSS + QA40 A1/A2/A5/A6): «N תשלומים / העברות של X» ⇒ N × X.

חוב 1,200 ₪. קודם: «שילמתי 2 תשלומים של 400» (= 800) ⇒ «טוען/ת ששילם/ה 1,200 ₪» והתזכורות הושהו;
«העברתי 3 העברות של 400» (= 1,200) ⇒ «חלק (3 ₪)»; «שני תשלומים של 700» (= 1,400) ⇒ בלי אות עודף.
"""
import pytest

from app.conversation import Intent, _paid_n_of_x_958, respond
from evals.harness import build_ctx


def _d(text, total=120000):
    return respond(text, build_ctx({"total": total, "name": "דנה כהן"}))


PARTIAL = [
    ("שילמתי 2 תשלומים של 400", 80000),
    ("שילמתי שני תשלומים של 400", 80000),
    ("שילמתי 2 תשלומים של 400 ש\"ח", 80000),
    ("שילמתי 2 תשלומים של 400 כל אחד", 80000),
    ("שילמתי 2 תשלומים בסך 400", 80000),
    ("העברתי שתי העברות של 300", 60000),
    ("I paid 2 payments of 400", 80000),
    ("I paid 2 installments of 400 each", 80000),
    ("I made two payments of 300", 60000),
]


@pytest.mark.parametrize(("text", "agorot"), PARTIAL)
def test_partial_is_count_times_amount(text, agorot):
    d = _d(text)
    assert d.intent == Intent.PAID_CLAIM
    assert d.paid_agorot == agorot, (d.paid_agorot, d.tags, d.owner_summary)
    assert "partial" in d.tags
    assert "1,200 ₪. התזכורות הושהו" not in d.owner_summary


@pytest.mark.parametrize("text", ["העברתי 3 העברות של 400", "העברתי שלוש העברות של 400", "שילמתי 3 תשלומים של 400 שקל",
                                  "שילמתי 12 תשלומים של 100"])
def test_full_when_product_equals_debt(text):
    d = _d(text)   # QA40 A5: היה «חלק (3 ₪)»
    assert d.paid_agorot == 120000, (d.paid_agorot, d.tags, d.owner_summary)
    assert "partial" not in d.tags and "overpaid_claim" not in d.tags


OVER = [("שילמתי שני תשלומים של 700", 140000), ("שילמתי 2 תשלומים של 1,000", 200000)]


@pytest.mark.parametrize(("text", "agorot"), OVER)
def test_overpaid_when_product_exceeds_debt(text, agorot):
    d = _d(text)   # QA40 A6
    assert d.paid_agorot == agorot
    assert "overpaid_claim" in d.tags


# מה שבמכוון לא מוכפל: יתרה / עתיד / שלילה לפני הספירה, סכום אחר שכבר נאמר, תשלומים שנכשלו, סכום זעיר, ספירה בלי סכום.
NOT_MULTIPLIED = [
    "שילמתי 400 ונשארו 2 תשלומים של 400",
    "שילמתי, נשארו 2 תשלומים של 400",
    "שילמתי ונשארו עוד 2 תשלומים של 400",
    "שילמתי ואשלם 2 תשלומים של 400",
    "לא שילמתי 2 תשלומים של 400",
    "שילמתי 2 תשלומים של 400 שחזרו",
    "שילמתי 2 תשלומים של 400 אבל שניהם חזרו",
    "i paid 2 payments of 400 but both bounced",
    "i paid, 2 payments of 400 left",
    "i paid but still have 2 payments of 400",
    "i will make 2 payments of 400",
    "שילמתי 2 תשלומים של 5",
    "שילמתי 2 תשלומים",
    "שילמתי 40 תשלומים של 400",
    "שילמתי 2 תשלומים של 50%",
]


@pytest.mark.parametrize("text", NOT_MULTIPLIED)
def test_not_multiplied(text):
    assert _paid_n_of_x_958(text.translate(str.maketrans("םןץףך", "מנצפכ"))) is None


@pytest.mark.parametrize(("text", "agorot"), [("שילמתי 400 ונשארו 2 תשלומים של 400", 40000)])
def test_remaining_installments_do_not_inflate_paid(text, agorot):
    d = _d(text)
    assert d.paid_agorot == agorot and "partial" in d.tags


@pytest.mark.parametrize("text", ["שילמתי, נשארו 2 תשלומים של 400", "i paid but still have 2 payments of 400",
                                  "שילמתי 2 תשלומים של 400 שחזרו"])
def test_remaining_or_failed_never_reads_800(text):
    assert _d(text).paid_agorot != 80000


def test_foreign_currency_not_read_as_shekels():
    d = _d("שילמתי 2 תשלומים של 400 דולר")
    assert d.paid_agorot is None and "paid_foreign_currency" in d.tags


CONTROLS = [("שילמתי פעמיים 300", 60000), ("I paid 300 twice", 60000), ("שילמתי 600", 60000)]


@pytest.mark.parametrize(("text", "agorot"), CONTROLS)
def test_controls_unchanged(text, agorot):
    assert _d(text).paid_agorot == agorot
