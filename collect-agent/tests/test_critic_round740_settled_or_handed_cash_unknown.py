"""מבקר 740 · GGGGGGGGGGGGGGGGGGG: «התחשבנו כבר» / «I gave the money to your worker» ⇒ UNKNOWN (בלי השהיה).

«נתתי את הכסף לעובד שלכם», «שילמתי לטכנאי במזומן», «I paid the technician in cash», «I gave a check to the driver»
⇒ PAID_CLAIM (השהיה עד בדיקה). אבל טענת תשלום/התחשבנות בניסוח קרוב — «I gave the money to your worker»,
«I handed the cash to your guy», «I gave the cash to your employee», «we settled it already», «I settled it with your
partner», «סגרנו כבר את החשבון», «סגרתי איתו את החשבון», «התחשבנו כבר» ⇒ UNKNOWN: אין השהיה, והתזכורות ממשיכות
ללקוח/ה שאומר/ת שהחוב נסגר.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

SETTLED = [
    "I gave the money to your worker",
    "I handed the cash to your guy",
    "I gave the cash to your employee",
    "we settled it already",
    "I settled it with your partner",
    "סגרנו כבר את החשבון",
    "סגרתי איתו את החשבון",
    "התחשבנו כבר",
]
CONTROLS = ["נתתי את הכסף לעובד שלכם", "שילמתי לטכנאי במזומן", "I paid the technician in cash",
            "I gave a check to the driver", "שילמתי"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="GGGGGGGGGGGGGGGGGGG: התחשבנות / מסירת מזומן ⇒ UNKNOWN")
@pytest.mark.parametrize("text", SETTLED)
def test_settled_or_handed_cash_is_paid_claim(text):
    d = _d(text)
    assert d.intent.name == "PAID_CLAIM", (text, d.intent.name)


@pytest.mark.parametrize("text", CONTROLS)
def test_controls_paid_claim(text):
    assert _d(text).intent.name == "PAID_CLAIM"


@pytest.mark.parametrize("text", ["I'll give the money to your worker tomorrow", "נסגור את החשבון ביום שישי"])
def test_controls_future_not_paid(text):
    assert _d(text).intent.name != "PAID_CLAIM"


@pytest.mark.xfail(strict=True, reason="GGGGGGGGGGGGGGGGGGG: end-to-end — אין השהיה")
def test_e2e_settled_pauses(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "התחשבנו כבר")
    assert "לא זיהיתי" not in (out.get("owner_summary") or "")


def test_e2e_control(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "נתתי את הכסף לעובד שלכם")
    assert "לא זיהיתי" not in (out.get("owner_summary") or "")
