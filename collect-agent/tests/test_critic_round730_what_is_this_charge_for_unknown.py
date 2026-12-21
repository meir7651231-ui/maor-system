"""מבקר 730 · WWWWWWWWWWWWWWWWWW: «על מה החוב?» ⇒ UNKNOWN.

«על מה החיוב הזה?» ו«על מה זה?» מזוהים כבקשת פירוט (COPY_REQUEST), אבל
אותה שאלה בניסוחים קרובים — «על מה החוב?», «מה זה החיוב הזה?», «על מה אני
משלם?», «what's this for?», «what am I being charged for?» — נופלת ל-UNKNOWN:
הלקוח ששואל על מה החוב לא מקבל פירוט, ובעל העסק מקבל «לא זיהיתי».
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

WHAT_FOR = [
    "על מה החוב?",
    "מה זה החיוב הזה?",
    "על מה אני משלם?",
    "what's this for?",
    "what is this payment for?",
    "what am I being charged for?",
    "what's this charge?",
    "I don't know what this is for",
]
CONTROLS = ["על מה החיוב הזה?", "על מה זה?", "שלחו לי חשבונית", "send me an invoice"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="WWWWWWWWWWWWWWWWWW: «על מה החוב?» ⇒ UNKNOWN")
@pytest.mark.parametrize("text", WHAT_FOR)
def test_what_is_this_charge_for_is_detail_request(text):
    d = _d(text)
    assert d.intent.name == "COPY_REQUEST", (text, d.intent.name)


@pytest.mark.parametrize("text", CONTROLS)
def test_controls_detail_request(text):
    assert _d(text).intent.name == "COPY_REQUEST"


@pytest.mark.parametrize("text", ["לא מכיר את החיוב הזה", "who is this?", "מי זה?"])
def test_controls_not_detail(text):
    assert _d(text).intent.name != "COPY_REQUEST"


@pytest.mark.xfail(strict=True, reason="WWWWWWWWWWWWWWWWWW: end-to-end ⇒ «לא זיהיתי»")
def test_e2e_what_for_not_unknown(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "על מה החוב?")
    assert "לא זיהיתי" not in (out.get("owner_summary") or "")


def test_e2e_control(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "על מה החיוב הזה?")
    assert "לא זיהיתי" not in (out.get("owner_summary") or "")
