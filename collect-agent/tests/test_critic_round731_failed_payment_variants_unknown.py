"""מבקר 731 · XXXXXXXXXXXXXXXXXX: תקלת תשלום בניסוח קרוב ⇒ UNKNOWN.

«מנסה לשלם ולא מצליחה», «לא נותן לי לשלם», «I tried to pay but got an error»
מזוהים כתקלת תשלום (HOW_TO_PAY + payment_failed, 730), אבל «ניסיתי לשלם ולא
הצלחתי», «ניסיתי לשלם, יש שגיאה», «the site won't let me pay», «got an error
trying to pay», «error when paying», «it won't let me pay» ⇒ UNKNOWN: לקוח
שמנסה לשלם ונתקע לא מקבל קישור חלופי, ובעל העסק מקבל «לא זיהיתי».
«לא מצליחה לשלם» בלי «ניסיתי» נשאר לא-תקלה (730 — אולי מחסור בכסף).
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

FAILED = [
    "ניסיתי לשלם ולא הצלחתי",
    "ניסיתי לשלם, יש שגיאה",
    "the site won't let me pay",
    "it won't let me pay",
    "got an error trying to pay",
    "error when paying",
]
CONTROLS = ["מנסה לשלם ולא מצליחה", "לא נותן לי לשלם", "I tried to pay but got an error", "הכרטיס נדחה"]

SHORTAGE = ["ניסיתי לשלם ולא הצלחתי בגלל שאין לי כסף", "I tried to pay but I don't have the money"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="XXXXXXXXXXXXXXXXXX: תקלת תשלום ⇒ UNKNOWN")
@pytest.mark.parametrize("text", FAILED)
def test_failed_payment_variant_detected(text):
    d = _d(text)
    assert d.intent.name == "HOW_TO_PAY" and "payment_failed" in d.tags, (text, d.intent.name, d.tags)


@pytest.mark.parametrize("text", CONTROLS)
def test_controls_failed_payment(text):
    d = _d(text)
    assert d.intent.name == "HOW_TO_PAY" and "payment_failed" in d.tags


@pytest.mark.parametrize("text", SHORTAGE)
def test_controls_money_shortage_not_tech(text):
    assert _d(text).intent.name == "CANT_PAY"


@pytest.mark.xfail(strict=True, reason="XXXXXXXXXXXXXXXXXX: end-to-end ⇒ «לא זיהיתי»")
def test_e2e_failed_variant_not_unknown(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "ניסיתי לשלם ולא הצלחתי")
    assert "לא זיהיתי" not in (out.get("owner_summary") or "")


def test_e2e_control(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "מנסה לשלם ולא מצליחה")
    assert "לא זיהיתי" not in (out.get("owner_summary") or "")
