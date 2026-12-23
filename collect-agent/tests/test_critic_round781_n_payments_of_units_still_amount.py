"""מבקר 781 · VVVVVVVVVVVVVVVVVVVV 🟠: שארית 780 — «2 תשלומים של 10 שיעורים» ⇒ 20 ₪ (יחידה שאינה כסף מוכפלת).

2dc39cc7 סגר את «2 תשלומים של 12 חודשים» (וגם שבועות/שנים/ימים ⇒ בלי סכום), אבל יחידות אחרות עדיין מוכפלות לשקלים:
«שילמתי 2 תשלומים של 12 שעות» ⇒ 24 ₪, «…של 10 שיעורים» ⇒ 20 ₪, «…של 20 מפגשים» ⇒ 40 ₪, «שילמתי 3 תשלומים של 10 דקות»
⇒ 30 ₪ — כרטיס «טוען/ת ששילם/ה חלק (20 ₪) מתוך 1,200 ₪». וגם: «I paid twice, 50% each» / «שילמתי פעמיים, כל פעם 50 אחוז»
(=100%) ⇒ overpaid «ייתכן תשלום כפול שדורש החזר».
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

UNITS = [("שילמתי 2 תשלומים של 12 שעות", 2400), ("שילמתי 2 תשלומים של 10 שיעורים", 2000),
         ("שילמתי 2 תשלומים של 20 מפגשים", 4000), ("שילמתי 3 תשלומים של 10 דקות", 3000)]
PERCENT = ["I paid twice, 50% each", "שילמתי פעמיים, כל פעם 50 אחוז"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="VVVVVVVVVVVVVVVVVVVV: «2 תשלומים של 10 שיעורים» ⇒ 20 ₪")
@pytest.mark.parametrize(("text", "bogus"), UNITS)
def test_non_money_unit_not_multiplied(text, bogus):
    d = _d(text)
    assert d.paid_agorot != bogus, (d.paid_agorot, d.owner_summary)


@pytest.mark.xfail(strict=True, reason="VVVVVVVVVVVVVVVVVVVV: «twice, 50% each» ⇒ overpaid/החזר")
@pytest.mark.parametrize("text", PERCENT)
def test_twice_half_percent_not_overpaid(text):
    assert "overpaid_claim" not in _d(text).tags


@pytest.mark.parametrize("text", ["שילמתי 2 תשלומים של 12 חודשים", "שילמתי 2 תשלומים של 4 שבועות"])
def test_control_time_units_no_amount(text):
    assert _d(text).paid_agorot is None


def test_control_money_multiplied():
    assert _d("שילמתי 2 תשלומים של 50").paid_agorot == 10000
