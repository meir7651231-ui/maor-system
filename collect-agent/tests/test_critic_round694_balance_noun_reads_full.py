"""מבקר 694 (MMMMMMMMMMMMMMMMM 🔴): טענת תשלום + «היתרה היא 300» / «remaining balance of 300» ⇒ נרשם 1,200 מלא.
חוב 1,200 ₪. «שילמתי, נשארה יתרה של 300» / «I paid, there's a balance of 300» ⇒ partial. אבל יתרה שנאמרת כשם-עצם
בלי פועל «נשאר / יש» — «שילמתי, היתרה היא 300», «שילמתי, יתרה של 300», «שילמתי, יתרה 300 ₪», «I paid, remaining
balance of 300», «I paid, a balance of 300 remains» ⇒ PAID_CLAIM מלא בלי partial: בעל העסק «טוען/ת ששילם/ה 1,200 ₪.
התזכורות הושהו» — הלקוח עצמו אמר שנשארה יתרה.
בקרות: «שילמתי, נשארה יתרה של 300» / «שילמתי, יש עוד יתרה של 300» / «I paid, there's a balance of 300» / «שילמתי,
נשארו 300» ⇒ partial; «שילמתי, חסר עוד 0» ⇒ מלא.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.xfail(strict=True, reason="MMMMMMMMMMMMMMMMM: יתרה כשם-עצם נקראת כתשלום מלא")
@pytest.mark.parametrize("text", ["שילמתי, היתרה היא 300", "שילמתי, יתרה של 300", "שילמתי, יתרה 300 ₪",
                                  "I paid, remaining balance of 300", "I paid, a balance of 300 remains"])
def test_balance_noun_not_full(text):
    d = _d(text)
    assert "partial" in d.tags or "1,200 ₪. התזכורות הושהו" not in _pre(d), (d.tags, _pre(d))


@pytest.mark.parametrize("text", ["שילמתי, נשארה יתרה של 300", "שילמתי, יש עוד יתרה של 300",
                                  "I paid, there's a balance of 300", "שילמתי, נשארו 300"])
def test_control_partial(text):
    assert "partial" in _d(text).tags


def test_control_zero_missing():
    assert "partial" not in _d("שילמתי, חסר עוד 0").tags


@pytest.mark.xfail(strict=True, reason="MMMMMMMMMMMMMMMMM: מקצה לקצה")
def test_end_to_end_balance_is(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי, היתרה היא 300")
    assert "1,200 ₪. התזכורות הושהו" not in (out.get("owner_summary") or "").split("ההודעה:")[0]


def test_control_end_to_end_balance_left(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי, נשארה יתרה של 300")
    assert "חלק" in (out.get("owner_summary") or "").split("ההודעה:")[0]
