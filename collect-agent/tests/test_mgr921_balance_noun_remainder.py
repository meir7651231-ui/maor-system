"""מנהל 921 (מבקר 694 · MMMMMMMMMMMMMMMMM 🔴): טענת תשלום + יתרה שנאמרת כשם-עצם בלי פועל «נשאר / יש» — «שילמתי,
היתרה היא 300» / «יתרה של 300» / «I paid, remaining balance of 300» ⇒ נרשם «שילם/ה 1,200 ₪ + התזכורות הושהו».
עכשיו: חלקי + «נשארו 300 ₪», כמו «שילמתי, נשאר עוד 300». היתרה כמושא התשלום («שילמתי את היתרה של 300»), שאלה /
תנאי / ציטוט / שלילה, יתרה ששולמה / יתרת זכות / יתרה בבנק — כמו קודם.
"""
import pytest

from app.conversation import _balance_noun_to_rem_921, respond
from evals.harness import build_ctx

FULL = "1,200 ₪. התזכורות הושהו"


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.parametrize("text", [
    "שילמתי, היתרה היא 300", "שילמתי, יתרה של 300", "שילמתי, יתרה 300 ₪", "שילמתי והיתרה היא 300",
    "שילמתי אבל היתרה עומדת על 300", "שילמתי, היתרה לתשלום 300 ש\"ח", "שילמתי. היתרה היא 300",
    "I paid, remaining balance of 300", "I paid, a balance of 300 remains", "I paid and the balance is 300",
    "I paid, the outstanding balance is 300", "I paid but balance of 300",
])
def test_balance_noun_is_partial_with_remainder(text):
    d = _d(text)
    assert "partial" in d.tags, (d.tags, _pre(d))
    assert FULL not in _pre(d)
    assert "נשארו 300 ₪ לתשלום" in _pre(d), _pre(d)
    assert "300" not in d.reply          # הסכום לא מאושר ללקוח


@pytest.mark.parametrize("text", [
    # שאלה / תנאי / ציטוט / שלילה / אפס
    "שילמתי, אם היתרה היא 300 תגידו", "שילמתי, היתרה היא 300?", "שילמתי, כתוב שהיתרה היא 300",
    "שילמתי, אין יתרה של 300", "שילמתי, היתרה היא 0", "I paid, is the balance 300?",
    # יתרה ששולמה / יתרת זכות / בבנק
    "שילמתי, היתרה 300 שולמה", "שילמתי, היתרה היא 300 לזכותי", "שילמתי, יתרה של 300 בבנק",
    "שילמתי, היתרה שלי בבנק היא 300", "I paid, balance of 300 was paid", "I paid, the balance is 300 in my favor",
    "I paid, the balance is 300 in my account", "I paid, my bank balance is 300",
])
def test_not_a_remaining_debt_stays_full(text):
    d = _d(text)
    assert "partial" not in d.tags, (d.tags, _pre(d))
    assert "נשארו 300" not in _pre(d)


@pytest.mark.parametrize("text", ["שילמתי את היתרה של 300", "I paid the balance of 300"])
def test_balance_as_the_paid_object_is_unchanged(text):
    """היתרה היא מה ששולם — 300 ₪ כסכום ששולם, כמו לפני התיקון; לא «נשארו 300»."""
    d = _d(text)
    assert "(300 ₪)" in _pre(d) and "נשארו 300" not in _pre(d), _pre(d)


def test_paid_amount_plus_balance_noun():
    ok = _d("שילמתי 900, היתרה היא 300")
    assert "partial" in ok.tags and "remainder_mismatch" not in ok.tags and "(900 ₪)" in _pre(ok)
    bad = _d("שילמתי 900, היתרה היא 500")          # לא מסתכם ⇒ האות של 918
    assert "remainder_mismatch" in bad.tags, _pre(bad)


@pytest.mark.parametrize("text,expected", [
    ("שילמתי, היתרה היא 300", "שילמתי, נשאר עוד 300"),
    ("i paid, remaining balance of 300", "i paid, there's a balance of 300"),
    ("שילמתי את היתרה של 300", "שילמתי את היתרה של 300"),
    ("אמ היתרה היא 300 תגידו", "אמ היתרה היא 300 תגידו"),
    ("היתרה 300 שולמה", "היתרה 300 שולמה"),
    ("יתרה גדולה", "יתרה גדולה"), ("", ""),
])
def test_helper(text, expected):
    assert _balance_noun_to_rem_921(text) == expected
