"""מנהל 924 (שארית 921 (ד)): «שילמתי היום היתרה 300» — היתרה באה מיד אחרי פועל-תשלום + תואר-זמן, בלי פסיק / «ו» ⇒
נרשם «שילם/ה 1,200 ₪ + התזכורות הושהו», בעוד «שילמתי היום, היתרה 300» כבר היה חלקי. עכשיו: חלקי + «נשארו 300 ₪».
התנאי: היתרה **מיודעת** ובלי «את» (מושא מיודע דורש «את» ⇒ זה משפט חדש, לא מה ששולם). באנגלית נדרש אוגד / מפריד,
כי «I paid today the balance of 300» הוא מושא תקין.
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
    "שילמתי היום היתרה 300", "שילמתי אתמול היתרה היא 300", "שילמתי כבר היתרה 300 ₪", "העברתי היום היתרה 300",
    "שילמנו הבוקר יתרת החוב 300", "כבר שילמתי היום היתרה: 300", "שילמתי היום היתרה של 300",
    "אני שילמתי אתמול היתרה עומדת על 300", "שילמתי היום היתרה היא שלוש מאות",
    "I paid today the balance is 300", "I paid yesterday balance: 300",
    "we paid this morning the remaining balance is 300",
    "I've paid it today the balance stands at 300",
])
def test_balance_right_after_pay_verb_is_partial_with_remainder(text):
    d = _d(text)
    assert "partial" in d.tags, (d.tags, _pre(d))
    assert FULL not in _pre(d)
    assert "נשארו 300 ₪ לתשלום" in _pre(d), _pre(d)
    assert "300" not in d.reply          # הסכום לא מאושר ללקוח


@pytest.mark.parametrize("text", [
    "שילמתי היום את היתרה 300",          # «את» ⇒ היתרה היא מה ששולם
    "שילמתי היום יתרה של 300",           # מושא לא-מיודע — תקין בלי «את»
    "שילמתי היתרה 300",                  # בלי תואר-זמן — לא הורחב (שארית)
    "שילמתי היום היתרה 300 שולמה", "שילמתי היום היתרה 300?", "שילמתי היום היתרה 0",
    "שילמתי היום היתרה שלי בבנק 300", "שילמתי היום היתרה 300 לזכותי",
    "I paid today the balance of 300",   # מושא תקין באנגלית
    "I paid today balance 300", "I already paid the balance is 300", "I paid the balance is 300",
    "I paid today the balance is 300 paid", "I paid today my bank balance is 300",
])
def test_not_a_remaining_debt_stays_full(text):
    d = _d(text)
    assert "partial" not in d.tags, (d.tags, _pre(d))
    assert "נשארו 300" not in _pre(d)


@pytest.mark.parametrize("text", ["אם שילמתי היום היתרה 300", "לא שילמתי היום היתרה 300"])
def test_condition_and_negation_are_not_a_payment_claim(text):
    d = _d(text)
    assert "partial" not in d.tags and FULL not in _pre(d) and "נשארו 300" not in _pre(d)


def test_paid_amount_then_balance_without_comma():
    ok = _d("שילמתי היום 900 היתרה 300")
    assert "partial" in ok.tags and "(900 ₪)" in _pre(ok) and "remainder_mismatch" not in ok.tags


def test_comma_form_unchanged():
    d = _d("שילמתי היום, היתרה 300")
    assert "partial" in d.tags and "נשארו 300 ₪ לתשלום" in _pre(d)
