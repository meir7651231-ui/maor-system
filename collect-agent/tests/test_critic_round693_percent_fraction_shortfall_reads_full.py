"""מבקר 693 (LLLLLLLLLLLLLLLLL 🔴): טענת תשלום + «חסר עוד X%» / «חסר עוד רבע» ⇒ נרשם 1,200 מלא.
חוב 1,200 ₪. «שילמתי, נשארו עוד 50%» / «I paid, 50% left to pay» / «שילמתי, חסר עוד חצי» ⇒ partial. אבל חוסר שנכתב
כאחוז או כשבר עם «חסר» / «still missing» — «שילמתי, חסר עוד 50%», «שילמתי, חסרים עוד 30 אחוז», «I paid, 50% still
missing», «I paid, 25 percent still missing», «שילמתי, חסר עוד רבע», «I paid, a quarter still missing» ⇒ PAID_CLAIM
מלא בלי partial: בעל העסק «טוען/ת ששילם/ה 1,200 ₪. התזכורות הושהו» — הלקוח עצמו אמר שחסר חלק מהחוב.
בקרות: «שילמתי, נשארו עוד 50%» / «I paid, 50% left to pay» / «שילמתי, חסר עוד חצי» / «שילמתי 50%» ⇒ partial;
«שילמתי, חסר עוד 0%» ⇒ מלא.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.xfail(strict=True, reason="LLLLLLLLLLLLLLLLL: חוסר באחוז / שבר נקרא כתשלום מלא")
@pytest.mark.parametrize("text", ["שילמתי, חסר עוד 50%", "שילמתי, חסרים עוד 30 אחוז", "I paid, 50% still missing",
                                  "I paid, 25 percent still missing", "שילמתי, חסר עוד רבע",
                                  "I paid, a quarter still missing"])
def test_percent_fraction_shortfall_not_full(text):
    d = _d(text)
    assert "partial" in d.tags or "1,200 ₪. התזכורות הושהו" not in _pre(d), (d.tags, _pre(d))


@pytest.mark.parametrize("text", ["שילמתי, נשארו עוד 50%", "I paid, 50% left to pay", "שילמתי, חסר עוד חצי",
                                  "שילמתי 50%"])
def test_control_partial(text):
    assert "partial" in _d(text).tags


def test_control_zero_percent():
    assert "partial" not in _d("שילמתי, חסר עוד 0%").tags


@pytest.mark.xfail(strict=True, reason="LLLLLLLLLLLLLLLLL: מקצה לקצה")
def test_end_to_end_missing_percent(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי, חסר עוד 50%")
    assert "1,200 ₪. התזכורות הושהו" not in (out.get("owner_summary") or "").split("ההודעה:")[0]


def test_control_end_to_end_left_percent(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי, נשארו עוד 50%")
    assert "חלק" in (out.get("owner_summary") or "").split("ההודעה:")[0]
