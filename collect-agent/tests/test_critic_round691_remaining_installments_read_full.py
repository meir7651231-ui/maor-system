"""מבקר 691 (JJJJJJJJJJJJJJJJJ 🔴): טענת תשלום + «נשארו עוד N תשלומים» בניסוח אחר ⇒ נרשם 1,200 מלא.
חוב 1,200 ₪. «שילמתי, נשארו עוד 2 תשלומים» / «שילמתי, נשאר עוד תשלום אחד» ⇒ partial (גם installment_count_claim).
אבל אותה הודעה בניסוח אחר — «I paid, 2 installments left», «I paid, one more installment left», «I paid, 2
installments still missing», «שילמתי, יש עוד 2 תשלומים», «שילמתי, חסרים עוד 2 תשלומים» ⇒ PAID_CLAIM מלא בלי
partial: בעל העסק «טוען/ת ששילם/ה 1,200 ₪. התזכורות הושהו» — הלקוח עצמו אמר שנשארו תשלומים.
בקרות: «שילמתי, נשארו עוד 2 תשלומים» / «שילמתי, נשאר עוד תשלום אחד» / «I paid 2 of 3 installments» / «I paid the
first installment» ⇒ partial; «שילמתי, חסר עוד 0» ⇒ מלא.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.xfail(strict=True, reason="JJJJJJJJJJJJJJJJJ: תשלומים שנותרו נקראים כתשלום מלא")
@pytest.mark.parametrize("text", ["I paid, 2 installments left", "I paid, one more installment left",
                                  "I paid, 2 installments still missing", "שילמתי, יש עוד 2 תשלומים",
                                  "שילמתי, חסרים עוד 2 תשלומים"])
def test_remaining_installments_not_full(text):
    d = _d(text)
    assert "partial" in d.tags or "1,200 ₪. התזכורות הושהו" not in _pre(d), (d.tags, _pre(d))


@pytest.mark.parametrize("text", ["שילמתי, נשארו עוד 2 תשלומים", "שילמתי, נשאר עוד תשלום אחד",
                                  "I paid 2 of 3 installments", "I paid the first installment"])
def test_control_partial(text):
    assert "partial" in _d(text).tags


def test_control_zero_missing():
    assert "partial" not in _d("שילמתי, חסר עוד 0").tags


@pytest.mark.xfail(strict=True, reason="JJJJJJJJJJJJJJJJJ: מקצה לקצה")
def test_end_to_end_installments_left(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "I paid, 2 installments left")
    assert "1,200 ₪. התזכורות הושהו" not in (out.get("owner_summary") or "").split("ההודעה:")[0]


def test_control_end_to_end_installments_he(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי, נשארו עוד 2 תשלומים")
    assert "חלק" in (out.get("owner_summary") or "").split("ההודעה:")[0]
