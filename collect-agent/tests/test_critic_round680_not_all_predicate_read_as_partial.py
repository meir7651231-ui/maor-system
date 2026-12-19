"""מבקר 680 (YYYYYYYYYYYYYYYY 🔴): «לא הכול» שמתאר משהו אחר (לא את התשלום) ⇒ תשלום מלא נרשם כחלקי.
מנהל 901 (`_NOT_ALL_HE_901`) סגר את 679: «שילמתי אבל לא הכול» ⇒ partial. אבל כל «לא הכול» אחרי טענת תשלום נתפס,
גם כשיש לו נשוא אחר: «שילמתי, לא הכל היה ברור לי בחשבון», «שילמתי, אבל לא הכל בסדר עם הקישור» (רגרסיה של 901 —
לפני 901 נרשמו 1,200 מלא) ⇒ partial: בעל העסק «שילם/ה חלק מתוך 1,200 ₪. לבדוק ולעדכן יתרה», הלקוח «רשמנו
שהעברתם חלק». אותו דבר (קיים לפני 901): «שילמתי, לא הכל עבר חלק באתר» («חלק» = smoothly), «שילמתי את הכול, לא את
חלקו», «I paid, not everything was clear on the site», «I paid it all, not part of it».
בקרות: «שילמתי אבל לא הכול» / «שילמתי לא הכל» ⇒ partial (901); «שילמתי את הכול» / «שילמתי הכל, לא חסר כלום» ⇒ מלא.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.xfail(strict=True, reason="YYYYYYYYYYYYYYYY — «לא הכול» עם נשוא אחר נקרא כתשלום חלקי")
@pytest.mark.parametrize("text", ["שילמתי, לא הכל היה ברור לי בחשבון", "שילמתי, אבל לא הכל בסדר עם הקישור",
                                  "שילמתי, לא הכל עבר חלק באתר", "שילמתי את הכול, לא את חלקו",
                                  "I paid, not everything was clear on the site", "I paid it all, not part of it"])
def test_not_all_about_something_else_not_partial(text):
    d = _d(text)
    assert "partial" not in d.tags and "חלק מתוך" not in _pre(d), (d.tags, _pre(d))


@pytest.mark.parametrize("text", ["שילמתי אבל לא הכול", "שילמתי לא הכל", "העברתי אבל לא את כל החוב"])
def test_control_901_partial(text):
    assert "partial" in _d(text).tags


@pytest.mark.parametrize("text", ["שילמתי את הכול", "שילמתי הכל, לא חסר כלום"])
def test_control_full(text):
    d = _d(text)
    assert "partial" not in d.tags and d.paid_agorot == 120000


@pytest.mark.xfail(strict=True, reason="YYYYYYYYYYYYYYYY — מקצה לקצה")
def test_end_to_end_link_issue_not_partial(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי, אבל לא הכל בסדר עם הקישור")
    assert "חלק מתוך" not in (out.get("owner_summary") or "").split("ההודעה:")[0]


def test_control_end_to_end_901(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי אבל לא הכול")
    assert "חלק" in (out.get("owner_summary") or "").split("ההודעה:")[0]
