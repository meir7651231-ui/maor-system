"""מבקר 729 (VVVVVVVVVVVVVVVVVV 🟠): שאלת אמצעי-תשלום בניסוחים נפוצים ⇒ UNKNOWN — הלקוח שרוצה לשלם לא מקבל קישור.
«what's your bank account?», «what are your bank details?», «send me your bank details», «what's the account number?»,
«can I do a bank transfer?», «do you take paybox?», «do you accept bit?», «אפשר העברה בנקאית?» ⇒ UNKNOWN: אין
תשובה ללקוח (הוא שאל איך לשלם), ובעל העסק מקבל «❓ לא זיהיתי».
בקרות: «how can I pay?», «can I pay with bit?», «can I pay via paybox?», «מה מספר החשבון?», «פרטי חשבון בנק בבקשה»,
«אפשר בפייבוקס?» ⇒ HOW_TO_PAY; «don't send me bank details» (882) ⇒ לא HOW_TO_PAY.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


BANK_Q = [
    "what's your bank account?", "what are your bank details?", "send me your bank details",
    "what's the account number?", "can I do a bank transfer?", "do you take paybox?", "do you accept bit?",
    "אפשר העברה בנקאית?",
]


@pytest.mark.xfail(strict=True, reason="VVVVVVVVVVVVVVVVVV: שאלת אמצעי-תשלום ⇒ UNKNOWN")
@pytest.mark.parametrize("text", BANK_Q)
def test_payment_method_question_how_to_pay(text):
    assert _d(text).intent.name == "HOW_TO_PAY"


@pytest.mark.parametrize("text", ["how can I pay?", "can I pay with bit?", "can I pay via paybox?", "מה מספר החשבון?",
                                  "פרטי חשבון בנק בבקשה", "אפשר בפייבוקס?"])
def test_control_how_to_pay(text):
    assert _d(text).intent.name == "HOW_TO_PAY"


def test_control_negated_bank_details():
    assert _d("don't send me bank details").intent.name != "HOW_TO_PAY"


@pytest.mark.xfail(strict=True, reason="VVVVVVVVVVVVVVVVVV")
def test_end_to_end_bank_details(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "what are your bank details?")
    assert "לא זיהיתי" not in (out.get("owner_summary") or "")


def test_control_end_to_end_how_to_pay(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "how can I pay?")
    assert "לא זיהיתי" not in (out.get("owner_summary") or "")
