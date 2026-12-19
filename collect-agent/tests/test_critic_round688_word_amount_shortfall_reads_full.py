"""מבקר 688 (GGGGGGGGGGGGGGGGG 🔴): טענת תשלום + חוסר שנכתב במילים / עם סימן מטבע / עם k ⇒ נרשם 1,200 מלא.
חוב 1,200 ₪. 905/911 תופסים «שילמתי, חסר עוד 300» / «חסר עוד 1500» (ספרות) ⇒ partial. אבל אותו חוסר כשהסכום
נכתב במילים או בצורה אחרת — «שילמתי, חסר עוד שלוש מאות», «שילמתי, נשארו עוד שלוש מאות», «I paid, three hundred
still missing», «I paid, $300 still missing», «I paid, 1k still missing» ⇒ PAID_CLAIM מלא בלי partial: בעל העסק
«טוען/ת ששילם/ה 1,200 ₪. התזכורות הושהו» — הלקוח עצמו אמר שעוד חסר כסף.
בקרות: «שילמתי, חסר עוד 300» / «שילמתי, חסר עוד 300 ₪» / «I paid, 300 still missing» / «שילמתי חלק, נשארו שלוש
מאות» / «I paid, I still owe you three hundred» ⇒ partial; «שילמתי, חסר עוד 0» ⇒ מלא.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.xfail(strict=True, reason="GGGGGGGGGGGGGGGGG: חוסר במילים / $ / k נקרא כתשלום מלא")
@pytest.mark.parametrize("text", ["שילמתי, חסר עוד שלוש מאות", "שילמתי, נשארו עוד שלוש מאות",
                                  "I paid, three hundred still missing", "I paid, $300 still missing",
                                  "I paid, 1k still missing"])
def test_word_amount_shortfall_not_full(text):
    d = _d(text)
    assert "partial" in d.tags or "1,200 ₪. התזכורות הושהו" not in _pre(d), (d.tags, _pre(d))


@pytest.mark.parametrize("text", ["שילמתי, חסר עוד 300", "שילמתי, חסר עוד 300 ₪", "I paid, 300 still missing",
                                  "שילמתי חלק, נשארו שלוש מאות", "I paid, I still owe you three hundred"])
def test_control_partial(text):
    assert "partial" in _d(text).tags


def test_control_zero_missing():
    assert "partial" not in _d("שילמתי, חסר עוד 0").tags


@pytest.mark.xfail(strict=True, reason="GGGGGGGGGGGGGGGGG: מקצה לקצה")
def test_end_to_end_missing_words(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי, חסר עוד שלוש מאות")
    assert "1,200 ₪. התזכורות הושהו" not in (out.get("owner_summary") or "").split("ההודעה:")[0]


def test_control_end_to_end_missing_digits(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי, חסר עוד 300")
    assert "חלק" in (out.get("owner_summary") or "").split("ההודעה:")[0]
