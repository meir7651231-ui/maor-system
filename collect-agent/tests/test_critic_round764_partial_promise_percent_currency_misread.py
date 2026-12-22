"""מבקר 764 · EEEEEEEEEEEEEEEEEEEE 🟠 (תקיפת f30c1884 — partial_promise של 760): אחוז ומטבע נקראים כשקלים.

היתרה 1,200 ₪. התיקון של 760 מוסיף לכרטיס «התחייב/ה לשלם X ₪ (חלק מתוך 1,200 ₪; היתרה … נשארת פתוחה)». אבל:
- «אשלם 50 אחוז היום» / «I'll pay 50 percent today» ⇒ promised_agorot=5,000 ⇒ «התחייב/ה לשלם 50 ₪ … היתרה 1,150 ₪»
  (50% = 600 ₪). בעל העסק מצפה ל-50 ₪ ורואה «יתרה 1,150».
- «אשלם 500 דולר היום» ⇒ «התחייב/ה לשלם 500 ₪ … היתרה 700 ₪» — הדולר נמחק (בקבלות הדולר כבר מטופל בנפרד).
בקרות: «אשלם 500 היום» ⇒ 500 ₪ partial; «אשלם 1200 היום» ⇒ לא partial.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

MISREAD = ["אשלם 50 אחוז היום", "I'll pay 50 percent today", "אשלם 500 דולר היום"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="EEEEEEEEEEEEEEEEEEEE: «50 אחוז» ⇒ «50 ₪»; «500 דולר» ⇒ «500 ₪»")
@pytest.mark.parametrize("text", MISREAD)
def test_percent_or_currency_not_read_as_shekels(text):
    d = _d(text)
    assert d.promised_agorot not in (5000, 50000), (d.promised_agorot, d.owner_summary)


def test_control_shekel_partial():
    d = _d("אשלם 500 היום")
    assert d.promised_agorot == 50000 and "partial_promise" in d.tags


def test_control_full_amount_not_partial():
    assert "partial_promise" not in _d("אשלם 1200 היום").tags
