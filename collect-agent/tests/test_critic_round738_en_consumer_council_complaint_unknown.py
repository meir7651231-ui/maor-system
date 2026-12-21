"""מבקר 738 · EEEEEEEEEEEEEEEEEEE: איום בתלונה למועצה לצרכנות / לרשות להגנת הצרכן באנגלית ⇒ UNKNOWN.

«אני אתלונן במועצה לצרכנות», «אני אגיש תלונה לרשות להגנת הצרכן», «I'll file a complaint with consumer protection»,
«I'll report you to the police» ⇒ LEGAL (השהיה + 🔴 «הזכיר/ה עו"ד / תביעה / תלונה»). אבל «I'm going to report you to
the consumer council», «I'm reporting you to the consumer protection authority», «I'll complain to the Israel Consumer
Council» ⇒ UNKNOWN (בעוד «I'm filing a complaint with the consumer council» ⇒ LEGAL): אין השהיה,
התזכורות ממשיכות אחרי איום בתלונה רשמית.
שוליים שלא נבדקים כאן: «I'll leave a bad review», «אני אכתוב עליכם ביקורת» ⇒ UNKNOWN.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

EN_COUNCIL = [
    "I'm going to report you to the consumer council",
    "I'm reporting you to the consumer protection authority",
    "I'll complain to the Israel Consumer Council",
]
CONTROLS = ["אני אתלונן במועצה לצרכנות", "אני אגיש תלונה לרשות להגנת הצרכן",
            "I'll file a complaint with consumer protection", "I'll report you to the police", "I'll sue you",
            "I'm filing a complaint with the consumer council"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="EEEEEEEEEEEEEEEEEEE: תלונה למועצה לצרכנות באנגלית ⇒ UNKNOWN")
@pytest.mark.parametrize("text", EN_COUNCIL)
def test_en_consumer_council_complaint_is_legal(text):
    d = _d(text)
    assert d.intent.name == "LEGAL", (text, d.intent.name)


@pytest.mark.parametrize("text", CONTROLS)
def test_controls_legal(text):
    assert _d(text).intent.name == "LEGAL"


@pytest.mark.parametrize("text", ["the consumer council website says I can pay in installments", "how can I pay?"])
def test_controls_mention_not_threat(text):
    assert _d(text).intent.name != "LEGAL"


@pytest.mark.xfail(strict=True, reason="EEEEEEEEEEEEEEEEEEE: end-to-end ⇒ «לא זיהיתי» בלי השהיה")
def test_e2e_council_not_unknown(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "I'm going to report you to the consumer council")
    assert "לא זיהיתי" not in (out.get("owner_summary") or "")


def test_e2e_control(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "אני אתלונן במועצה לצרכנות")
    assert "לא זיהיתי" not in (out.get("owner_summary") or "")
