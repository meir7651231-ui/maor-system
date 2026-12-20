"""מבקר 714 (GGGGGGGGGGGGGGGGGG 🟠): «שילמתי 300 יותר מדי» / «I paid 300 extra» ⇒ נרשם תשלום חלקי של 300.
חוב 1,200 ₪. «שילמתי 1500, כלומר 300 יותר», «שילמתי פעמיים», «I paid twice» ⇒ overpaid_claim (ייתכן החזר). אבל כשהלקוח
נוקב רק בעודף — «שילמתי 300 יותר מדי», «שילמתי 300 שקל יותר מהנדרש», «שילמתי 300 מעבר לחוב», «I paid 300 too much»,
«I paid 300 extra», «I paid 300 more than needed» ⇒ partial, paid_agorot=30000, בעל העסק מקבל «ששילם/ה חלק (300 ₪)
מתוך 1,200 ₪», והלקוח מקבל «רשמנו שהעברתם חלק מהסכום (300 ₪)… נחזור אליכם לגבי היתרה» — לקוח ששילם יותר מדי
נרדף על 900 ₪.
בקרות: «שילמתי 1500, כלומר 300 יותר» / «שילמתי פעמיים» ⇒ overpaid_claim; «שילמתי 300» ⇒ partial 300 (תשלום חלקי אמיתי).
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.xfail(strict=True, reason="GGGGGGGGGGGGGGGGGG: עודף נקרא כתשלום חלקי")
@pytest.mark.parametrize("text", ["שילמתי 300 יותר מדי", "שילמתי 300 שקל יותר מהנדרש", "שילמתי 300 מעבר לחוב",
                                  "I paid 300 too much", "I paid 300 extra", "I paid 300 more than needed"])
def test_overpaid_by_not_partial(text):
    d = _d(text)
    assert "partial" not in d.tags and "חלק (300 ₪)" not in _pre(d) and "חלק מהסכום (300 ₪)" not in d.reply


@pytest.mark.parametrize("text", ["שילמתי 1500, כלומר 300 יותר", "שילמתי פעמיים"])
def test_control_overpaid(text):
    assert "overpaid_claim" in _d(text).tags


def test_control_real_partial():
    d = _d("שילמתי 300")
    assert "partial" in d.tags and d.paid_agorot == 30000


@pytest.mark.xfail(strict=True, reason="GGGGGGGGGGGGGGGGGG: מקצה לקצה")
def test_end_to_end(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי 300 יותר מדי")
    assert "חלק (300 ₪)" not in (out.get("owner_summary") or "").split("ההודעה:")[0]
