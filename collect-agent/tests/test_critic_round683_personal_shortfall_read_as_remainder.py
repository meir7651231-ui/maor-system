"""מבקר 683 (BBBBBBBBBBBBBBBBB 🔴): מחסור כספי אישי אחרי טענת תשלום ⇒ נקרא כיתרה (רגרסיה של 905).
מנהל 905 (`stated_remainder_905`) הפך «חסר 300» / «נשאר 300» ליתרה מוצהרת. אבל גם כשהלקוח מספר על הכיס שלו —
«שילמתי, חסרים לי 300 לסוף החודש», «שילמתי, חסר לי 300 לשכר דירה», «שילמתי, ועכשיו חסר לי 300 לקניות»,
«I paid, now I'm 300 short for rent», «I paid, I'm 300 short this month» ⇒ partial: בעל העסק «שילם/ה חלק מתוך
1,200 ₪… לדבריו/ה נשארו 300 ₪ לתשלום — כלומר שולמו כ-900 ₪». לפני 905 (worktree 83953589) ⇒ 1,200 מלא.
בקרות: «שילמתי, חסר עוד 300» / «שילמתי, נשאר עוד 300» ⇒ partial (905/899); «שילמתי» ⇒ בלי.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.xfail(strict=True, reason="BBBBBBBBBBBBBBBBB — מחסור אישי נקרא כיתרת חוב")
@pytest.mark.parametrize("text", ["שילמתי, חסרים לי 300 לסוף החודש", "שילמתי, חסר לי 300 לשכר דירה",
                                  "שילמתי, ועכשיו חסר לי 300 לקניות", "I paid, now I'm 300 short for rent",
                                  "I paid, I'm 300 short this month"])
def test_personal_shortfall_not_debt_remainder(text):
    d = _d(text)
    assert "partial" not in d.tags and "שולמו כ-900" not in _pre(d), (d.tags, _pre(d))


@pytest.mark.parametrize("text", ["שילמתי, חסר עוד 300", "שילמתי, נשאר עוד 300"])
def test_control_905_remainder(text):
    assert "partial" in _d(text).tags


def test_control_plain_paid():
    assert "partial" not in _d("שילמתי").tags


@pytest.mark.xfail(strict=True, reason="BBBBBBBBBBBBBBBBB — מקצה לקצה")
def test_end_to_end_rent_shortfall(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי, חסר לי 300 לשכר דירה")
    assert "חלק מתוך" not in (out.get("owner_summary") or "").split("ההודעה:")[0]


def test_control_end_to_end_905(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי, חסר עוד 300")
    assert "חלק" in (out.get("owner_summary") or "").split("ההודעה:")[0]
