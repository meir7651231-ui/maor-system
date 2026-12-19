"""מבקר 678 (WWWWWWWWWWWWWWWW 🔴): «שילמתי, נשארה יתרה» בלי סכום ששולם ⇒ נרשם כתשלום מלא, התזכורות מושהות.
חוב 1,200 ₪. «שילמתי אבל נשאר עוד 300», «שילמתי, את היתרה אשלם בשבוע הבא», «שילמתי אבל עוד לא את השאר»,
«I paid but there's still 300 left», «I paid but I still owe 300», «I paid but the rest is coming next week»,
«I paid only part», «I paid part» ⇒ PAID_CLAIM בלי partial; בעל העסק «טוען/ת ששילם/ה 1,200 ₪. התזכורות הושהו» —
הלקוח עצמו אמר שנשארה יתרה. 633/847 נעלו רק ניסוח עם סכום ששולם («שילמתי 600, את היתרה אשלם מחר»).
בקרות: «שילמתי חלק» / «I paid half» / «I paid but not all of it» ⇒ partial; «שילמתי» / «I paid 1200» ⇒ בלי.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.xfail(strict=True, reason="WWWWWWWWWWWWWWWW — יתרה מוצהרת בלי סכום ⇒ תשלום מלא")
@pytest.mark.parametrize("text", ["שילמתי אבל נשאר עוד 300", "שילמתי, את היתרה אשלם בשבוע הבא",
                                  "שילמתי אבל עוד לא את השאר", "I paid but there's still 300 left",
                                  "I paid but I still owe 300", "I paid but the rest is coming next week",
                                  "I paid only part", "I paid part"])
def test_declared_remainder_not_reported_as_full(text):
    d = _d(text)
    assert "partial" in d.tags or "1,200 ₪. התזכורות הושהו" not in _pre(d), (d.tags, _pre(d))


@pytest.mark.parametrize("text", ["שילמתי חלק", "I paid half", "I paid but not all of it"])
def test_control_partial(text):
    assert "partial" in _d(text).tags


@pytest.mark.parametrize("text", ["שילמתי", "I paid 1200"])
def test_control_full(text):
    assert "partial" not in _d(text).tags


@pytest.mark.xfail(strict=True, reason="WWWWWWWWWWWWWWWW — מקצה לקצה")
def test_end_to_end_remainder_left(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי אבל נשאר עוד 300")
    assert "חלק" in (out.get("owner_summary") or "").split("ההודעה:")[0]


def test_control_end_to_end_partial(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי חלק")
    assert "חלק" in (out.get("owner_summary") or "").split("ההודעה:")[0]
