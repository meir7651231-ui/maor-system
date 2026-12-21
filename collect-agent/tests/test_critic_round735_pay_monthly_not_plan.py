"""מבקר 735 · BBBBBBBBBBBBBBBBBBB: «אפשר לשלם כל חודש?» / «can I pay monthly?» ⇒ לא בקשת פריסה.

«אפשר בתשלומים חודשיים?», «אפשר לשלם בכל חודש קצת?», «can I pay in monthly installments?», «I can pay 200 a month»
⇒ PLAN_REQUEST (טיוטת פריסה לבעל העסק). אבל:
- «can I pay monthly?», «can I pay it monthly?» ⇒ HOW_TO_PAY — נשלח קישור לסכום המלא, בקשת הפריסה אובדת;
- «אפשר לשלם כל חודש?», «אפשר לשלם חודשי?», «could I pay a bit each month?» ⇒ UNKNOWN.
וגם «אפשר לשלם חצי עכשיו?», «אפשר לשלם חלק עכשיו?» ⇒ UNKNOWN (המקבילות האנגליות ⇒ HOW_TO_PAY).
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

MONTHLY = [
    "can I pay monthly?",
    "can I pay it monthly?",
    "אפשר לשלם כל חודש?",
    "אפשר לשלם חודשי?",
    "could I pay a bit each month?",
]
PART_NOW_HE = ["אפשר לשלם חצי עכשיו?", "אפשר לשלם חלק עכשיו?"]
CONTROLS = ["אפשר בתשלומים חודשיים?", "אפשר לשלם בכל חודש קצת?", "can I pay in monthly installments?",
            "I can pay 200 a month", "אפשר ב-3 תשלומים?"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="BBBBBBBBBBBBBBBBBBB: «לשלם כל חודש» ⇒ לא PLAN_REQUEST")
@pytest.mark.parametrize("text", MONTHLY)
def test_pay_monthly_is_plan_request(text):
    d = _d(text)
    assert d.intent.name == "PLAN_REQUEST", (text, d.intent.name)


@pytest.mark.xfail(strict=True, reason="BBBBBBBBBBBBBBBBBBB: «לשלם חצי/חלק עכשיו?» ⇒ UNKNOWN")
@pytest.mark.parametrize("text", PART_NOW_HE)
def test_part_now_question_not_unknown(text):
    assert _d(text).intent.name != "UNKNOWN"


@pytest.mark.parametrize("text", CONTROLS)
def test_controls_plan_request(text):
    assert _d(text).intent.name == "PLAN_REQUEST"


@pytest.mark.parametrize("text", ["how can I pay?", "can I pay with bit?"])
def test_controls_how_to_pay(text):
    assert _d(text).intent.name == "HOW_TO_PAY"


@pytest.mark.xfail(strict=True, reason="BBBBBBBBBBBBBBBBBBB: end-to-end ⇒ «לא זיהיתי»")
def test_e2e_monthly_not_unknown(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "אפשר לשלם כל חודש?")
    assert "לא זיהיתי" not in (out.get("owner_summary") or "")


def test_e2e_control(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "אפשר בתשלומים חודשיים?")
    assert "לא זיהיתי" not in (out.get("owner_summary") or "")
