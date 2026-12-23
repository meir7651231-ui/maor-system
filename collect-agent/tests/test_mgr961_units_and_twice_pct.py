"""מנהל 961 · מבקר 781 (VVVVVVVVVVVVVVVVVVVV): יחידה שאינה כסף אחרי «N תשלומים של X» לא מוכפלת לשקלים, ו«פעמיים,
כל פעם 50%» אינו תשלום כפול. חוב 1,200 ₪. הבקרות נועלות שסכומים אמיתיים עדיין מוכפלים."""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


NOT_MONEY = ["שילמתי 2 תשלומים של 12 שעות", "שילמתי 2 תשלומים של 10 שיעורים", "שילמתי 2 תשלומים של 20 מפגשים",
             "שילמתי 3 תשלומים של 10 דקות", "שילמתי 2 תשלומים של 10 טיפולים", "שילמתי שני תשלומים של 10 שיעור",
             "העברתי 3 העברות של 15 חבילות", "I paid 2 payments of 12 hours", "I paid 2 payments of 10 lessons",
             "I made two payments of 20 sessions", "I paid 3 payments of 10 classes"]
MONEY = [("שילמתי 2 תשלומים של 50", 10000), ("שילמתי 2 תשלומים של 400 שקלים", 80000),
         ("שילמתי 2 תשלומים של 400 נוספים", 80000), ("שילמתי 2 תשלומים של 400 אתמול", 80000),
         ("העברתי 3 העברות של 400", 120000), ("I paid 2 payments of 400 shekels", 80000),
         ("I paid 2 payments of 400 thanks", 80000), ("I paid 2 payments of 400 yesterday", 80000)]


@pytest.mark.parametrize("text", NOT_MONEY)
def test_unit_after_number_is_not_an_amount(text):
    d = _d(text)
    assert d.intent is Intent.PAID_CLAIM and d.paid_agorot is None, (text, d.paid_agorot)
    assert "overpaid_claim" not in d.tags, (text, d.tags)


@pytest.mark.parametrize(("text", "agorot"), MONEY)
def test_real_amounts_still_multiplied(text, agorot):
    assert _d(text).paid_agorot == agorot, text


@pytest.mark.parametrize("text", ["I paid twice, 50% each", "I paid twice, each time 50%",
                                  "שילמתי פעמיים, כל פעם 50 אחוז", "שילמתי פעמיים 50% כל פעם"])
def test_twice_percent_each_is_not_double_payment(text):
    d = _d(text)
    assert d.intent is Intent.PAID_CLAIM and "overpaid_claim" not in d.tags and d.paid_agorot is None, (text, d.tags)


@pytest.mark.parametrize("text", ["שילמתי פעמיים", "I paid twice", "I accidentally paid the whole thing twice"])
def test_plain_twice_still_flags_possible_refund(text):
    assert "overpaid_claim" in _d(text).tags, text


@pytest.mark.parametrize("text", ["העברתי 3 העברות", "העברתי 3 העברות של 12 חודשים", "הפקדתי 2 הפקדות",
                                  "I transferred 3 transfers"])
def test_count_of_transfers_is_not_an_amount(text):
    d = _d(text)
    assert d.intent is Intent.PAID_CLAIM and d.paid_agorot is None, (text, d.paid_agorot)
