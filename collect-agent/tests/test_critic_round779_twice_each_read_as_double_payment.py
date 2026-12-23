"""מבקר 779 · TTTTTTTTTTTTTTTTTTTT 🟠: «I paid twice, 400 each» (=800 ₪, חלקי) ⇒ overpaid_claim + «החזר».

יתרה 1,200 ₪. «I paid 400 twice» / «שילמתי פעמיים 400» ⇒ partial 800 ₪ (תקין); אבל כשהסכום בא אחרי פסיק עם «each» /
«כל פעם» — «I paid twice, 400 each», «I paid twice, 300 each time», «שילמתי פעמיים, כל פעם 400» ⇒ overpaid_claim בלי
paid_agorot, ולבעלים «ייתכן תשלום כפול שדורש החזר» — לקוח/ה ששילם/ה 600–800 מתוך 1,200 מסומן/ת כמי שמגיע לו/ה החזר.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

CASES = [("I paid twice, 400 each", 80000), ("I paid twice, 300 each time", 60000),
         ("שילמתי פעמיים, כל פעם 400", 80000)]
CONTROLS = [("I paid 400 twice", 80000), ("שילמתי פעמיים 400", 80000)]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="TTTTTTTTTTTTTTTTTTTT: «twice, 400 each» ⇒ overpaid/החזר")
@pytest.mark.parametrize(("text", "agorot"), CASES)
def test_twice_each_is_partial_not_overpaid(text, agorot):
    d = _d(text)
    assert "overpaid_claim" not in d.tags and d.paid_agorot == agorot, (d.tags, d.paid_agorot)


@pytest.mark.parametrize(("text", "agorot"), CONTROLS)
def test_control_amount_twice_partial(text, agorot):
    d = _d(text)
    assert "partial" in d.tags and d.paid_agorot == agorot
