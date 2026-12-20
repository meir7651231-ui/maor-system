"""מבקר 718 (KKKKKKKKKKKKKKKKKK 🔴): גרש/אפוסטרוף כמפריד-אלפים ⇒ הסכום נחתך ל-1 ₪.
על חוב של 1,200 ₪: «שילמתי 1'200», «I paid 1'200», «שילמתי 1’200», «שילמתי 1׳200» (גרש עברי), «שילמתי 1'000»,
«I paid 1’000» ⇒ paid_agorot=100 ובעל העסק מקבל «טוען/ת ששילם/ה חלק (1 ₪) מתוך 1,200 ₪»; «שילמתי 1'500»
(יותר מהחוב) ⇒ partial 1 ₪ במקום overpaid.
בקרות: «שילמתי 1,200» / «1 200» / «1.200» ⇒ 120000 מלא; «שילמתי 1,000» ⇒ partial 100000.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.xfail(strict=True, reason="KKKKKKKKKKKKKKKKKK: גרש כמפריד-אלפים ⇒ 1 ₪")
@pytest.mark.parametrize("text,amt", [("שילמתי 1'200", 120000), ("I paid 1'200", 120000), ("שילמתי 1’200", 120000),
                                      ("שילמתי 1׳200", 120000), ("שילמתי 1'000", 100000), ("I paid 1’000", 100000),
                                      ("שילמתי 1'500", 150000)])
def test_apostrophe_thousands_amount(text, amt):
    d = _d(text)
    assert d.paid_agorot == amt and "(1 ₪)" not in _pre(d), (d.paid_agorot, _pre(d))


@pytest.mark.parametrize("text,amt", [("שילמתי 1,200", 120000), ("שילמתי 1 200", 120000),
                                      ("שילמתי 1.200", 120000), ("שילמתי 1,000", 100000)])
def test_control_other_separators(text, amt):
    assert _d(text).paid_agorot == amt


@pytest.mark.xfail(strict=True, reason="KKKKKKKKKKKKKKKKKK")
def test_end_to_end_apostrophe(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי 1'200")
    assert "(1 ₪)" not in (out.get("owner_summary") or "").split("ההודעה:")[0]


def test_control_end_to_end_comma(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי 1,000")
    assert "חלק (1,000" in (out.get("owner_summary") or "").split("ההודעה:")[0]
