"""מבקר 725 (RRRRRRRRRRRRRRRRRR 🟠): טענת אי-אספקה ⇒ UNKNOWN «לא זיהיתי» במקום DISPUTE.
«the service wasn't delivered», «the service wasn't delivered yet», «you didn't do the job»,
«the website isn't finished», «העבודה עוד לא נגמרה» ⇒ UNKNOWN:
בעל העסק מקבל «❓ הודעה שלא זיהיתי» ולא «🔴 חולק/ת על החוב … התזכורות הושהו».
בקרות: «you never delivered», «you didn't finish the job», «העבודה לא בוצעה», «הפרויקט לא הסתיים»,
«עוד לא סיימתם את העבודה», «the job wasn't finished» ⇒ DISPUTE.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="RRRRRRRRRRRRRRRRRR: אי-אספקה ⇒ UNKNOWN")
@pytest.mark.parametrize("text", ["the service wasn't delivered", "the service wasn't delivered yet",
                                  "you didn't do the job", "the website isn't finished", "העבודה עוד לא נגמרה"])
def test_non_delivery_is_dispute(text):
    assert _d(text).intent.name == "DISPUTE"


@pytest.mark.parametrize("text", ["you never delivered", "you didn't finish the job", "העבודה לא בוצעה",
                                  "הפרויקט לא הסתיים", "עוד לא סיימתם את העבודה", "the job wasn't finished"])
def test_control_dispute(text):
    assert _d(text).intent.name == "DISPUTE"


@pytest.mark.xfail(strict=True, reason="RRRRRRRRRRRRRRRRRR")
def test_end_to_end_not_delivered(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "the service wasn't delivered")
    assert "חולק/ת על החוב" in (out.get("owner_summary") or "")


def test_control_end_to_end_never_delivered(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "you never delivered")
    assert "חולק/ת על החוב" in (out.get("owner_summary") or "")
