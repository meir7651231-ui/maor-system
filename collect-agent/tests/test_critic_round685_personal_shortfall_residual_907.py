"""מבקר 685 (DDDDDDDDDDDDDDDDD 🔴): שארית 907 — מחסור/יתרה אישיים עם «לשלם את X» או «נשאר לי» ⇒ עדיין יתרת חוב.
907 (`_personal_shortfall_907`) הפריד «חסר לי 300 לשכר דירה» (אישי) מ«חסר לי 300 לשלם» (יתרה). אבל «לשלם» עם מושא
אחר נשאר יתרה: «שילמתי, חסר לי 300 לשלם את השכירות», «…לשלם את החשמל», «I paid, I'm 300 short to pay the rent»,
«I paid, now I'm 300 short to pay my bills»; וכך גם «נשאר לי» אישי: «שילמתי, נשאר לי 300 לחגים», «…לקניות»,
«שילמתי, נשארו לי 300 לסוף החודש» ⇒ partial, בעל העסק «נשארו 300 ₪ לתשלום — כלומר שולמו כ-900 ₪».
בקרות: «שילמתי, חסר לי 300 לשכר דירה» ⇒ מלא (907); «שילמתי, חסר לי 300 לשלם» / «שילמתי, חסר עוד 300» /
«שילמתי, חסר לי 300 כדי לסגור את החוב» ⇒ partial.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.xfail(strict=True, reason="DDDDDDDDDDDDDDDDD — מחסור אישי («לשלם את X» / «נשאר לי») נקרא כיתרת חוב")
@pytest.mark.parametrize("text", ["שילמתי, חסר לי 300 לשלם את השכירות", "שילמתי, חסר לי 300 לשלם את החשמל",
                                  "I paid, I'm 300 short to pay the rent", "I paid, now I'm 300 short to pay my bills",
                                  "שילמתי, נשאר לי 300 לחגים", "שילמתי, נשאר לי 300 לקניות",
                                  "שילמתי, נשארו לי 300 לסוף החודש"])
def test_personal_shortfall_not_debt_remainder(text):
    d = _d(text)
    assert "partial" not in d.tags and "שולמו כ-900" not in _pre(d), (d.tags, _pre(d))


def test_control_907_personal():
    assert "partial" not in _d("שילמתי, חסר לי 300 לשכר דירה").tags


@pytest.mark.parametrize("text", ["שילמתי, חסר לי 300 לשלם", "שילמתי, חסר עוד 300",
                                  "שילמתי, חסר לי 300 כדי לסגור את החוב"])
def test_control_debt_remainder(text):
    assert "partial" in _d(text).tags


@pytest.mark.xfail(strict=True, reason="DDDDDDDDDDDDDDDDD — מקצה לקצה")
def test_end_to_end_pay_the_rent(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי, חסר לי 300 לשלם את השכירות")
    assert "חלק מתוך" not in (out.get("owner_summary") or "").split("ההודעה:")[0]


def test_control_end_to_end_907(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי, חסר לי 300 לשכר דירה")
    assert "חלק מתוך" not in (out.get("owner_summary") or "").split("ההודעה:")[0]
