"""מבקר 720 (MMMMMMMMMMMMMMMMMM 🔴): שארית 718 (5ed53ad5) — גרש-אלפים **עם שבר עשרוני** ⇒ עדיין 1 ₪.
5ed53ad5 תיקן «שילמתי 1'200» ⇒ 120000 ו«1'000» ⇒ 100000. אבל עם אגורות: «I paid 1'200.50», «שילמתי 1'200.50»,
«שילמתי 1'200,50», «I paid 1’000.00», «שילמתי 1׳000.00» ⇒ paid_agorot=100 ובעל העסק מקבל «חלק (1 ₪) מתוך 1,200 ₪».
בקרות: «I paid 1'200» ⇒ 120000; «שילמתי 1'000» ⇒ 100000; «שילמתי 1,200.50» ⇒ 120050.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.xfail(strict=True, reason="MMMMMMMMMMMMMMMMMM: גרש-אלפים + אגורות ⇒ 1 ₪")
@pytest.mark.parametrize("text,amt", [("I paid 1'200.50", 120050), ("שילמתי 1'200.50", 120050),
                                      ("שילמתי 1'200,50", 120050), ("I paid 1’000.00", 100000),
                                      ("שילמתי 1׳000.00", 100000)])
def test_apostrophe_thousands_with_decimals(text, amt):
    d = _d(text)
    assert d.paid_agorot == amt and "(1 ₪)" not in _pre(d), (d.paid_agorot, _pre(d))


@pytest.mark.parametrize("text,amt", [("I paid 1'200", 120000), ("שילמתי 1'000", 100000),
                                      ("שילמתי 1,200.50", 120050)])
def test_control_718_fixed_and_comma_decimal(text, amt):
    assert _d(text).paid_agorot == amt


@pytest.mark.xfail(strict=True, reason="MMMMMMMMMMMMMMMMMM")
def test_end_to_end_apostrophe_decimal(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי 1'000.00")
    assert "(1 ₪)" not in (out.get("owner_summary") or "").split("ההודעה:")[0]


def test_control_end_to_end_apostrophe(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי 1'000")
    assert "חלק (1,000" in (out.get("owner_summary") or "").split("ההודעה:")[0]
