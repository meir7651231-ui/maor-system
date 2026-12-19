"""מבקר 682 (AAAAAAAAAAAAAAAAA 🔴): טענת תשלום + «חסר/יש עוד/still missing» ⇒ נרשם 1,200 מלא (שארית 899).
מנהל 899 תופס «נשאר עוד 300», «נותרו 300», «נשארה יתרה», «I paid, 300 left to pay», «there's 300 outstanding».
אבל מילות-חוסר שכנות נופלות: «שילמתי, חסר עוד 300», «שילמתי, חסרים 300», «שילמתי, יש עוד 300 לשלם», «שילמתי, יש
עוד יתרה», «I paid, 300 still missing», «I paid, there's still a balance», «I paid, still a balance of 300»,
«I paid, remaining 300» ⇒ PAID_CLAIM בלי partial; בעל העסק «טוען/ת ששילם/ה 1,200 ₪. התזכורות הושהו».
מנהל 905 (במקביל) סגר «חסר»/«חסרים»/«still missing»/«remaining 300» — נשארו «יש עוד…» ו-«still a balance».
בקרות: «שילמתי, נשאר עוד 300» / «I paid, 300 left to pay» / «חסר עוד 300» ⇒ partial (899/905);
«שילמתי» / «I paid the balance» ⇒ בלי.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.xfail(strict=True, reason="AAAAAAAAAAAAAAAAA — מילת חוסר אחרי טענת תשלום ⇒ תשלום מלא")
@pytest.mark.parametrize("text", ["שילמתי, יש עוד 300 לשלם", "שילמתי, יש עוד יתרה", "I paid, there's still a balance",
                                  "I paid, still a balance of 300"])
def test_shortfall_words_not_full_payment(text):
    d = _d(text)
    assert "partial" in d.tags, (d.tags, _pre(d))


@pytest.mark.parametrize("text", ["שילמתי, נשאר עוד 300", "I paid, 300 left to pay", "שילמתי, חסר עוד 300",
                                  "שילמתי, חסרים 300", "I paid, 300 still missing", "I paid, remaining 300"])
def test_control_899_905_partial(text):
    assert "partial" in _d(text).tags


@pytest.mark.parametrize("text", ["שילמתי", "I paid the balance"])
def test_control_full(text):
    assert "partial" not in _d(text).tags


@pytest.mark.xfail(strict=True, reason="AAAAAAAAAAAAAAAAA — מקצה לקצה")
def test_end_to_end_shortfall(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי, יש עוד יתרה")
    assert "חלק" in (out.get("owner_summary") or "").split("ההודעה:")[0]


def test_control_end_to_end_899(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי, נשאר עוד 300")
    assert "חלק" in (out.get("owner_summary") or "").split("ההודעה:")[0]
