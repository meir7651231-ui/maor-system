"""מבקר 679 (XXXXXXXXXXXXXXXX 🔴): «שילמתי אבל לא הכול» ⇒ נרשם 1,200 ₪ מלא (paid_agorot=120000), בלי partial.
חוב 1,200 ₪. «שילמתי אבל לא הכול», «שילמתי אבל לא הכל», «שילמתי, לא את כל הסכום» ⇒ PAID_CLAIM עם הסכום המלא
ממולא, בעל העסק «טוען/ת ששילם/ה 1,200 ₪. התזכורות הושהו» — השלילה «לא הכול» נבלעת ו«הכול» נקרא כ«שילמתי הכול».
גם «שילמתי, נשארו עוד כמה מאות», «I paid most of it», «I paid, some is still outstanding» ⇒ מלא (שארית 899).
באנגלית «I paid but not everything» ⇒ partial (897), ובעברית «שילמתי רק חלק מהסכום» / «שילמתי כמעט הכול» ⇒ partial.
בקרות: «שילמתי הכול, לא נשאר חוב» ⇒ 1,200 בלי partial; «שילמתי חלק» ⇒ partial.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.xfail(strict=True, reason="XXXXXXXXXXXXXXXX — «לא הכול» נקרא כתשלום מלא")
@pytest.mark.parametrize("text", ["שילמתי אבל לא הכול", "שילמתי אבל לא הכל", "שילמתי, לא את כל הסכום",
                                  "שילמתי, נשארו עוד כמה מאות", "I paid most of it",
                                  "I paid, some is still outstanding"])
def test_not_all_is_not_full_payment(text):
    d = _d(text)
    assert "partial" in d.tags and d.paid_agorot != 120000, (d.tags, d.paid_agorot, _pre(d))


@pytest.mark.parametrize("text", ["I paid but not everything", "שילמתי רק חלק מהסכום", "שילמתי כמעט הכול",
                                  "שילמתי חלק"])
def test_control_partial(text):
    assert "partial" in _d(text).tags


def test_control_paid_all():
    d = _d("שילמתי הכול, לא נשאר חוב")
    assert "partial" not in d.tags and d.paid_agorot == 120000


@pytest.mark.xfail(strict=True, reason="XXXXXXXXXXXXXXXX — מקצה לקצה")
def test_end_to_end_not_all(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי אבל לא הכול")
    assert "חלק" in (out.get("owner_summary") or "").split("ההודעה:")[0]


def test_control_end_to_end_partial(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי רק חלק מהסכום")
    assert "חלק" in (out.get("owner_summary") or "").split("ההודעה:")[0]
