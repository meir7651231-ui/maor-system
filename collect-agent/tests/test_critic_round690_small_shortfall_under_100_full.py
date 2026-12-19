"""מבקר 690 (IIIIIIIIIIIIIIIII 🔴): טענת תשלום + «חסר עוד X» כש-X < 100 בלי מטבע ⇒ נרשם 1,200 מלא.
חוב 1,200 ₪. 905/911/912 תופסים «שילמתי, חסר עוד 300» / «חסר עוד 100» / «חסר עוד שלוש מאות» ⇒ partial. אבל חוסר
קטן מ-100 בלי סימן מטבע — «שילמתי, חסר עוד 50», «שילמתי, חסר עוד 99», «שילמתי, חסר עוד חמישים», «שילמתי, חסרים
50», «I paid, 50 still missing», «I paid, fifty still missing» ⇒ PAID_CLAIM מלא בלי partial: בעל העסק «טוען/ת
ששילם/ה 1,200 ₪. התזכורות הושהו» — הלקוח עצמו אמר שעוד חסר כסף.
בקרות: «שילמתי, חסר עוד 100» / «שילמתי, חסר עוד 50 ש"ח» / «שילמתי, חסר עוד 10 שקל» / «שילמתי, נשארו עוד 50» /
«שילמתי, אני חייב לכם עוד 50» ⇒ partial; «שילמתי, חסר עוד 0» ⇒ מלא.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.xfail(strict=True, reason="IIIIIIIIIIIIIIIII: חוסר < 100 בלי מטבע נקרא כתשלום מלא")
@pytest.mark.parametrize("text", ["שילמתי, חסר עוד 50", "שילמתי, חסר עוד 99", "שילמתי, חסר עוד חמישים",
                                  "שילמתי, חסרים 50", "I paid, 50 still missing", "I paid, fifty still missing"])
def test_small_shortfall_not_full(text):
    d = _d(text)
    assert "partial" in d.tags or "1,200 ₪. התזכורות הושהו" not in _pre(d), (d.tags, _pre(d))


@pytest.mark.parametrize("text", ["שילמתי, חסר עוד 100", 'שילמתי, חסר עוד 50 ש"ח', "שילמתי, חסר עוד 10 שקל",
                                  "שילמתי, נשארו עוד 50", "שילמתי, אני חייב לכם עוד 50"])
def test_control_partial(text):
    assert "partial" in _d(text).tags


def test_control_zero_missing():
    assert "partial" not in _d("שילמתי, חסר עוד 0").tags


@pytest.mark.xfail(strict=True, reason="IIIIIIIIIIIIIIIII: מקצה לקצה")
def test_end_to_end_missing_50(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי, חסר עוד 50")
    assert "1,200 ₪. התזכורות הושהו" not in (out.get("owner_summary") or "").split("ההודעה:")[0]


def test_control_end_to_end_left_50(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי, נשארו עוד 50")
    assert "חלק" in (out.get("owner_summary") or "").split("ההודעה:")[0]
