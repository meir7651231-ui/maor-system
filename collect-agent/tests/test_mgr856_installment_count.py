"""מנהל 856 (מבקר 641 · LLLLLLLLLLLLLLL): ספירת תשלומים אינה סכום ואינה תשלום מלא.
חוב 1,200 ₪, בלי הסדר רשום.
(א) «שילמתי 2 מתוך 3 תשלומים» נקרא כ-2 ₪ («חלק מהסכום (2 ₪)»). עכשיו: חלקי בלי סכום + installment_count_claim.
(ב) «שילמתי את התשלום הראשון» / «תשלום אחד» נספר כטענה מלאה ⇒ «עצרנו את התזכורות». עכשיו: חלקי + הערה בכרטיס.
"""
from dataclasses import replace

import pytest

from app.conversation import INSTALLMENT_COUNT_TAG, _installment_count_856, respond
from evals.harness import build_ctx


def _d(text, total=120000):
    return respond(text, build_ctx({"total": total, "name": "דנה כהן"}))


COUNT_SOME = [
    "שילמתי 2 מתוך 3 תשלומים",
    "שילמתי 2 תשלומים מתוך 3",
    "שילמתי שניים מתוך שלושה תשלומים",
    "שילמתי תשלום 2 מתוך 3",
    "שילמתי 2 מתוך 3",
    "שילמתי 10 מתוך 12",
    "I paid 2 out of 3 payments",
    "I paid 2 of 3 installments",
]


@pytest.mark.parametrize("text", COUNT_SOME)
def test_n_of_m_is_a_count_not_an_amount(text):
    d = _d(text)
    assert d.paid_agorot is None, d.paid_agorot
    assert "partial" in d.tags and INSTALLMENT_COUNT_TAG in d.tags, d.tags
    assert "עצרנו את התזכורות" not in (d.reply or "")
    assert "חלק מהסכום." in (d.reply or ""), d.reply   # בלי סכום בסוגריים
    assert "ספירת תשלומים, לא סכום" in d.owner_summary


ONE_OF_SEVERAL = [
    "שילמתי את התשלום הראשון",
    "שילמתי את התשלום הראשון מתוך שלושה",
    "שילמתי תשלום ראשון",
    "שילמתי את התשלום השני",
    "שילמתי תשלום אחד",
    "שילמתי תשלום 1",
    "שילמתי אחד מהתשלומים",
    "I paid the first installment",
    "I paid one payment",
    "I paid one of the payments",
]


@pytest.mark.parametrize("text", ONE_OF_SEVERAL)
def test_one_installment_is_not_the_whole_debt(text):
    d = _d(text)
    assert "partial" in d.tags and INSTALLMENT_COUNT_TAG in d.tags, d.tags
    assert "עצרנו את התזכורות" not in (d.reply or "")
    assert "1,200 ₪. התזכורות הושהו" not in d.owner_summary


def test_card_quotes_the_customer_with_final_letters():
    s = _d("שילמתי 2 מתוך 3 תשלומים").owner_summary
    assert "«2 מתוך 3 תשלומים»" in s and "לא רשום הסדר תשלומים במערכת" in s


def test_amount_said_next_to_the_installment_is_kept():
    d = _d("שילמתי את התשלום הראשון, 400")
    assert d.paid_agorot == 40000 and "partial" in d.tags
    assert "(400 ₪)" in d.reply


def test_n_of_n_is_full_and_not_an_amount():
    d = _d("שילמתי 3 מתוך 3 תשלומים")
    assert d.paid_agorot is None and "partial" not in d.tags
    assert "עצרנו את התזכורות" in d.reply


# במכוון לא השתנה
UNCHANGED_FULL = [
    "שילמתי בתשלום אחד",            # אופן התשלום, לא ספירה
    "I paid in one payment",
    "שילמתי את כל התשלומים",
    "שילמתי את התשלום האחרון",
    "שילמתי שני תשלומים",           # בלי «מתוך» — לא ברור שנשאר משהו
    "העברתי את התשלום",
    "שילמתי תשלום אחד של 1200",     # סכום שנאמר מכסה את החוב
    "שילמתי את התשלום הראשון של 1200",
]


@pytest.mark.parametrize("text", UNCHANGED_FULL)
def test_not_a_partial_count(text):
    d = _d(text)
    assert "partial" not in d.tags and INSTALLMENT_COUNT_TAG not in d.tags, d.tags


@pytest.mark.parametrize("text,agorot", [
    ("שילמתי 500 מתוך 1200", 50000),          # סכום מתוך החוב — לא ספירה
    ("שילמתי 600 מתוך 2 תשלומים", 60000),
    ("שילמתי 600", 60000),
])
def test_real_amounts_still_read(text, agorot):
    d = _d(text)
    assert d.paid_agorot == agorot and INSTALLMENT_COUNT_TAG not in d.tags


def test_small_debt_bare_n_of_m_stays_an_amount():
    # חוב של 3 ₪: «שילמתי 2 מתוך 3» הוא סכום
    assert _d("שילמתי 2 מתוך 3", total=300).paid_agorot == 200


def test_currency_next_to_the_number_is_an_amount():
    assert _installment_count_856("שילמתי 2 ₪ מתוך 3 תשלומים", 120000)[0] == ""


def test_approved_plan_keeps_mgr292_behaviour():
    ctx = replace(build_ctx({"total": 120000, "name": "דנה כהן", "offered_n": 3}), plan_approved=True)
    d = respond("שילמתי את התשלום הראשון", ctx)
    assert "plan_installment_paid" in d.tags and INSTALLMENT_COUNT_TAG not in d.tags, d.tags
    d2 = respond("שילמתי 2 מתוך 3 תשלומים", ctx)
    assert d2.paid_agorot is None and "partial" in d2.tags and INSTALLMENT_COUNT_TAG in d2.tags
    assert "לא רשום הסדר" not in d2.owner_summary


def test_helper_shapes():
    assert _installment_count_856("שילמתי 2 מתוך 3 תשלומים", 120000)[0] == "some"
    assert _installment_count_856("שילמתי 3 מתוך 3 תשלומים", 120000)[0] == "all"
    assert _installment_count_856("שילמתי 1200", 120000) == ("", "שילמתי 1200", "")
    kind, masked, _ = _installment_count_856("שילמתי 2 מתוך 3 תשלומים", 120000)
    assert len(masked) == len("שילמתי 2 מתוך 3 תשלומים") and not any(c.isdigit() for c in masked)
