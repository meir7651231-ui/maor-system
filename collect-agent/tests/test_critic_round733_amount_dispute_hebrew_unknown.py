"""מבקר 733 · ZZZZZZZZZZZZZZZZZZ: מחלוקת על הסכום בניסוח קרוב ⇒ UNKNOWN.

«you overcharged me», «the agreed price was 800», «the quote was 800», «גבו ממני יותר ממה שסוכם»,
«סיכמנו על 800 ולא על 1200» ⇒ DISPUTE (השהיה + 🔴). אבל אותה טענה בניסוחים קרובים — «גביתם ממני יותר מדי»,
«חייבתם אותי ביותר מדי», «הצעת המחיר הייתה 800», «ההצעה הייתה 800», «המחיר שסוכם היה 800»,
«המחיר היה אמור להיות 800», «זה אמור להיות רק 800», «the price was supposed to be 800», «it should only be 800»
⇒ UNKNOWN: אין השהיה, והתזכורות על הסכום השנוי במחלוקת ממשיכות.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

AMOUNT_DISPUTE = [
    "גביתם ממני יותר מדי",
    "חייבתם אותי ביותר מדי",
    "הצעת המחיר הייתה 800",
    "ההצעה הייתה 800",
    "המחיר שסוכם היה 800",
    "המחיר היה אמור להיות 800",
    "זה אמור להיות רק 800",
    "the price was supposed to be 800",
    "it should only be 800",
]
CONTROLS = ["you overcharged me", "the agreed price was 800", "the quote was 800", "גבו ממני יותר ממה שסוכם",
            "סיכמנו על 800 ולא על 1200"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="ZZZZZZZZZZZZZZZZZZ: מחלוקת על הסכום ⇒ UNKNOWN")
@pytest.mark.parametrize("text", AMOUNT_DISPUTE)
def test_amount_dispute_detected(text):
    d = _d(text)
    assert d.intent.name == "DISPUTE", (text, d.intent.name)


@pytest.mark.parametrize("text", CONTROLS)
def test_controls_dispute(text):
    assert _d(text).intent.name == "DISPUTE"


@pytest.mark.parametrize("text", ["שילמתי 800", "I paid 800"])
def test_controls_paid_amount_not_dispute(text):
    assert _d(text).intent.name != "DISPUTE"


@pytest.mark.xfail(strict=True, reason="ZZZZZZZZZZZZZZZZZZ: end-to-end ⇒ «לא זיהיתי»")
def test_e2e_amount_dispute_not_unknown(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "גביתם ממני יותר מדי")
    assert "לא זיהיתי" not in (out.get("owner_summary") or "")


def test_e2e_control(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "you overcharged me")
    assert "לא זיהיתי" not in (out.get("owner_summary") or "")
