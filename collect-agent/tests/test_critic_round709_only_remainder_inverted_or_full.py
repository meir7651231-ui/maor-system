"""מבקר 709 (BBBBBBBBBBBBBBBBBB 🟠): «רק / only» לפני יתרה ⇒ היתרה נרשמת כסכום ששולם, או 1,200 מלא.
חוב 1,200 ₪. «I paid, 300 outstanding», «I paid, only 300 left», «שילמתי, נשארו רק 300» ⇒ partial + «נשארו 300 ₪»
(שולמו כ-900). אבל:
(א) «I paid, only 300 outstanding» / «I paid, just 300 outstanding» ⇒ «ששילם/ה חלק (300 ₪) מתוך 1,200 ₪» — הפוך: 300 הם
    מה שנשאר, לא מה ששולם (paid_agorot=30000).
(ב) «שילמתי, רק 300 נשארו», «שילמתי, רק 300 עוד לא», «I paid all but 300» ⇒ «ששילם/ה 1,200 ₪. התזכורות הושהו».
בקרות: «I paid, 300 outstanding» / «I paid, only 300 left» / «שילמתי, נשארו רק 300» ⇒ «נשארו 300 ₪»;
«I paid everything except 300» ⇒ partial.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.xfail(strict=True, reason="BBBBBBBBBBBBBBBBBB (א): only/just ⇒ היתרה נרשמת כששולמה")
@pytest.mark.parametrize("text", ["I paid, only 300 outstanding", "I paid, just 300 outstanding"])
def test_only_outstanding_not_recorded_as_paid(text):
    d = _d(text)
    assert d.paid_agorot != 30000 and "חלק (300 ₪)" not in _pre(d)


@pytest.mark.xfail(strict=True, reason="BBBBBBBBBBBBBBBBBB (ב): ⇒ 1,200 מלא")
@pytest.mark.parametrize("text", ["שילמתי, רק 300 נשארו", "שילמתי, רק 300 עוד לא", "I paid all but 300"])
def test_only_remainder_not_full(text):
    d = _d(text)
    assert "partial" in d.tags and "1,200 ₪. התזכורות הושהו" not in _pre(d)


@pytest.mark.parametrize("text", ["I paid, 300 outstanding", "I paid, only 300 left", "שילמתי, נשארו רק 300"])
def test_control_remainder(text):
    assert "נשארו 300 ₪" in _pre(_d(text))


def test_control_everything_except():
    assert "partial" in _d("I paid everything except 300").tags


@pytest.mark.xfail(strict=True, reason="BBBBBBBBBBBBBBBBBB: מקצה לקצה")
def test_end_to_end_only_outstanding(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "I paid, only 300 outstanding")
    assert "חלק (300 ₪)" not in (out.get("owner_summary") or "").split("ההודעה:")[0]
