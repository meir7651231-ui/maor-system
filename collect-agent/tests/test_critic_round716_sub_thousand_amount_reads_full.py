"""מבקר 716 (IIIIIIIIIIIIIIIIII 🔴): סכום «אלף» שבור מתחת ל-1 ⇒ «שילם/ה 1,200 ₪» (מלא), ו«חצי אלף» ⇒ 1,000 ₪.
על חוב של 1,200 ₪: «שילמתי 0.3 אלף», «שילמתי 0.5 אלף», «שילמתי 0.9 אלף», «שילמתי .5 אלף», «שילמתי 0,5 אלף»,
«I paid 0.3k», «I paid 0.5k», «שילמתי 0.5K» ⇒ אין partial ואין סכום, ובעל העסק מקבל «טוען/ת ששילם/ה 1,200 ₪»
(תשלום מלא) על 300–900 ₪. ו«שילמתי חצי אלף» ⇒ paid_agorot=100000 («חלק (1,000 ₪)») במקום 500 ₪.
בקרות: «שילמתי 1.2 אלף» / «I paid 1.2k» ⇒ 120000 מלא; «שילמתי 1.5 אלף» ⇒ overpaid; «שילמתי אלף» ⇒ partial 100000.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.xfail(strict=True, reason="IIIIIIIIIIIIIIIIII: 0.x אלף נקרא כתשלום מלא")
@pytest.mark.parametrize("text", ["שילמתי 0.3 אלף", "שילמתי 0.5 אלף", "שילמתי 0.9 אלף", "שילמתי .5 אלף",
                                  "שילמתי 0,5 אלף", "I paid 0.3k", "I paid 0.5k", "שילמתי 0.5K"])
def test_sub_thousand_not_full(text):
    d = _d(text)
    assert "partial" in d.tags and "ששילם/ה 1,200" not in _pre(d), (d.tags, _pre(d))


@pytest.mark.xfail(strict=True, reason="IIIIIIIIIIIIIIIIII: «חצי אלף» נקרא 1,000")
def test_half_thousand_is_500():
    d = _d("שילמתי חצי אלף")
    assert d.paid_agorot == 50000, d.paid_agorot


@pytest.mark.parametrize("text,amt", [("שילמתי 1.2 אלף", 120000), ("I paid 1.2k", 120000),
                                      ("שילמתי אלף", 100000), ("שילמתי 1.5 אלף", 150000)])
def test_control_thousands(text, amt):
    assert _d(text).paid_agorot == amt


def test_control_one_thousand_partial():
    assert "partial" in _d("שילמתי אלף").tags


@pytest.mark.xfail(strict=True, reason="IIIIIIIIIIIIIIIIII")
def test_end_to_end_sub_thousand(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי 0.3 אלף")
    assert "ששילם/ה 1,200" not in (out.get("owner_summary") or "").split("ההודעה:")[0]


def test_control_end_to_end_thousand(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי אלף")
    assert "חלק (1,000" in (out.get("owner_summary") or "").split("ההודעה:")[0]
