"""מבקר 734 · AAAAAAAAAAAAAAAAAAA: בקשה לדבר עם אדם / בעל העסק באנגלית ⇒ UNKNOWN.

בעברית «אני רוצה לדבר עם בן אדם», «אני רוצה לדבר עם מישהו», «אפשר לדבר עם בעל העסק?», «אפשר לדבר עם נציג?»
⇒ CALLBACK («מבקש/ת שתתקשרו»). באנגלית — «I want to talk to a human», «can I speak to the owner?»,
«I want to speak to your manager», «can I talk to a real person?», «I need to speak with a person»,
«can I talk to someone?», «let me talk to someone real» ⇒ UNKNOWN: לקוח שמבקש אדם מקבל «לא זיהיתי»,
ובעל העסק לא יודע שביקשו שיחה. «please call me» ⇒ CALLBACK (גם באנגלית) — רק הניסוח «לדבר עם» חסר.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

EN_HANDOFF = [
    "I want to talk to a human",
    "can I speak to the owner?",
    "I want to speak to your manager",
    "can I talk to a real person?",
    "I need to speak with a person",
    "can I talk to someone?",
    "let me talk to someone real",
]
CONTROLS = ["אני רוצה לדבר עם בן אדם", "אני רוצה לדבר עם מישהו", "אפשר לדבר עם בעל העסק?",
            "אפשר לדבר עם נציג?", "please call me", "תתקשרו אליי"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="AAAAAAAAAAAAAAAAAAA: בקשת אדם באנגלית ⇒ UNKNOWN")
@pytest.mark.parametrize("text", EN_HANDOFF)
def test_en_human_handoff_is_callback(text):
    d = _d(text)
    assert d.intent.name == "CALLBACK", (text, d.intent.name)


@pytest.mark.parametrize("text", CONTROLS)
def test_controls_callback(text):
    assert _d(text).intent.name == "CALLBACK"


@pytest.mark.parametrize("text", ["don't call me", "אל תתקשרו אליי"])
def test_controls_no_call_not_callback(text):
    assert _d(text).intent.name != "CALLBACK"


@pytest.mark.xfail(strict=True, reason="AAAAAAAAAAAAAAAAAAA: end-to-end ⇒ «לא זיהיתי»")
def test_e2e_en_handoff_not_unknown(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "I want to talk to a human")
    assert "לא זיהיתי" not in (out.get("owner_summary") or "")


def test_e2e_control(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "please call me")
    assert "לא זיהיתי" not in (out.get("owner_summary") or "")
