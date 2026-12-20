"""מבקר 715 (HHHHHHHHHHHHHHHHHH 🔴): שארית 910 — סכום ואחריו נמען-צד-שלישי ⇒ «נשארו 300 — שולמו כ-900».
910 (`_owe_third_party_910`) תופס «I still owe the bank 300» / «נשאר לי חוב לבנק» (נמען לפני הסכום). אבל כשהסכום
קודם לנמען — «I paid, 300 owed to the bank», «I paid, I still owe 300 to my landlord», «I paid, 300 owed to my mom»,
«I paid you, 300 still owed to the bank», «שילמתי, 300 עוד בחוב לבנק», «שילמתי, נשאר לי 300 לשלם לבנק»,
«שילמתי, נשאר לי 300 לשלם לעירייה» ⇒ partial, ובעל העסק מקבל «לדבריו/ה נשארו 300 ₪ לתשלום — כלומר שולמו כ-900 ₪»
על חוב לצד שלישי (חוב של 1,200 ₪).
בקרות: «I paid, I still owe 300 to you» / «שילמתי, נשאר לי 300 לשלם לכם» / «I paid, 300 still owed» /
«שילמתי, נשארו 300» ⇒ partial (שארית אצלנו); «I paid, I still owe the bank 300» ⇒ מלא (910).
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.xfail(strict=True, reason="HHHHHHHHHHHHHHHHHH: סכום לפני נמען צד-שלישי נקרא כיתרה אצלנו")
@pytest.mark.parametrize("text", ["I paid, 300 owed to the bank", "I paid, I still owe 300 to my landlord",
                                  "I paid, 300 owed to my mom", "I paid you, 300 still owed to the bank",
                                  "שילמתי, 300 עוד בחוב לבנק", "שילמתי, נשאר לי 300 לשלם לבנק",
                                  "שילמתי, נשאר לי 300 לשלם לעירייה"])
def test_amount_then_third_party_not_remainder(text):
    d = _d(text)
    assert "partial" not in d.tags and "שולמו כ-900" not in _pre(d), (d.tags, _pre(d))


@pytest.mark.parametrize("text", ["I paid, I still owe 300 to you", "שילמתי, נשאר לי 300 לשלם לכם",
                                  "I paid, 300 still owed", "שילמתי, נשארו 300"])
def test_control_remainder_with_us_partial(text):
    d = _d(text)
    assert "partial" in d.tags and "שולמו כ-900" in _pre(d)


def test_control_910_recipient_first_full():
    assert "partial" not in _d("I paid, I still owe the bank 300").tags


@pytest.mark.xfail(strict=True, reason="HHHHHHHHHHHHHHHHHH")
def test_end_to_end_owed_to_bank(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "I paid, 300 owed to the bank")
    assert "שולמו כ-900" not in (out.get("owner_summary") or "").split("ההודעה:")[0]


def test_control_end_to_end_owe_to_you(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "I paid, I still owe 300 to you")
    assert "שולמו כ-900" in (out.get("owner_summary") or "").split("ההודעה:")[0]
