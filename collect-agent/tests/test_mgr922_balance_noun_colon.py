"""מנהל 922 (שארית 921 (א)): «שילמתי, היתרה: 300» / «היתרה:300» / «I paid, balance: 300» / «balance - 300» — מפריד
צמוד למילה (בלי רווח לפניו) ⇒ נרשם «שילם/ה 1,200 ₪ + התזכורות הושהו», בעוד «היתרה היא 300» / «היתרה - 300» כבר היו
חלקי. עכשיו: חלקי + «נשארו 300 ₪». גם «יתרת חוב: 300» / «יתרת החוב 300». כל ההחרגות של 921 נשארות.
מבקר 695 (NNNNNNNNNNNNNNNNN 🔴) נסגר באותה הפעלה: סמיכות («יתרת התשלום 300») וסכום במילים («היתרה היא שלוש מאות» /
«the balance is three hundred»).
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

FULL = "1,200 ₪. התזכורות הושהו"


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.parametrize("text", [
    "שילמתי, היתרה: 300", "שילמתי, יתרה: 300 ₪", "שילמתי, היתרה:300", "שילמתי. יתרה לתשלום: 300",
    "שילמתי, היתרה - 300", "שילמתי, יתרת חוב: 300", "שילמתי, יתרת החוב 300", "שילמתי, יתרת החוב היא 300 ₪",
    "I paid, balance: 300", "I paid, balance - 300", "I paid, the remaining balance: 300",
    "שילמתי, יתרת התשלום 300", "שילמתי, היתרה היא שלוש מאות", "שילמתי, היתרה: שלוש מאות",
    "I paid, the balance is three hundred", "I paid, there's a balance of three hundred",
])
def test_separator_form_is_partial_with_remainder(text):
    d = _d(text)
    assert "partial" in d.tags, (d.tags, _pre(d))
    assert FULL not in _pre(d)
    assert "נשארו 300 ₪ לתשלום" in _pre(d), _pre(d)
    assert "300" not in d.reply          # הסכום לא מאושר ללקוח


@pytest.mark.parametrize("text", [
    "שילמתי, היתרה: 300?", "שילמתי, אם היתרה: 300 תגידו", "שילמתי, כתוב היתרה: 300", "שילמתי, היתרה: 0",
    "שילמתי, היתרה: 300 שולמה", "שילמתי, היתרה: 300 לזכותי", "שילמתי, היתרה שלי בבנק: 300",
    "שילמתי, יתרת חשבון: 300", "שילמתי, יתרת זכות: 300", "שילמתי, יתרת החוב 300 שולמה",
    "שילמתי, אין יתרת חוב של 300",   # «שילמתי את יתרת החוב 300» ⇒ test_mgr928 (חלקי 300)
    "I paid, balance: 300 paid", "I paid, bank balance: 300",
    "שילמתי, היתרה היא שלוש מאות שולמה", "שילמתי, היתרה היא שלוש מאות לזכותי", "שילמתי, היתרה היא שלוש מאות?",
    "שילמתי, היתרה שלי בבנק היא שלוש מאות", "שילמתי, היתרה היא אפס",
    "I paid, the balance is three hundred in my favor", "I paid, my bank balance is three hundred",
    "I paid, is the balance three hundred?", "I paid, the balance is zero",
])
def test_not_a_remaining_debt_stays_full(text):
    d = _d(text)
    assert "partial" not in d.tags, (d.tags, _pre(d))
    assert "נשארו 300" not in _pre(d)


@pytest.mark.parametrize("text", ["שילמתי את היתרה: 300", "I paid the balance: 300"])
def test_balance_as_the_paid_object_is_unchanged(text):
    d = _d(text)
    assert "(300 ₪)" in _pre(d) and "נשארו 300" not in _pre(d), _pre(d)


def test_paid_amount_plus_separator_balance():
    ok = _d("שילמתי 900, היתרה: 300")
    assert "partial" in ok.tags and "remainder_mismatch" not in ok.tags and "(900 ₪)" in _pre(ok)
    bad = _d("שילמתי 900, היתרה: 500")
    assert "remainder_mismatch" in bad.tags and "(900 ₪)" in _pre(bad)


def test_other_currency_is_partial_without_amount():
    """כלל 912: סכום במטבע שאינו מטבע החוב ⇒ חלקי, הסכום לא מוצג."""
    d = _d("I paid, remaining balance: $300")
    assert "partial" in d.tags and "נשארו 300" not in _pre(d) and FULL not in _pre(d)


def test_paid_amount_plus_balance_in_words():
    bad = _d("I paid 900, the balance is five hundred")
    assert "remainder_mismatch" in bad.tags and "(900 ₪)" in _pre(bad)
