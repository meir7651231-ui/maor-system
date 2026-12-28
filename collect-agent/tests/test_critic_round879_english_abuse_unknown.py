"""מבקר 879 · qqqqqqqqqqqqqqqqqqqqqqq 🟡: גסות באנגלית («go to hell», «screw you», «piss off») ⇒ UNKNOWN ❓.

«fuck you» / «you idiots» ⇒ ABUSIVE (תקין), ובעברית «לך לעזאזל» / «תלכו לעזאזל עם החוב שלכם» ⇒ ABUSIVE (תקין; תיקון 1070
שמר עליהם). אבל המקבילות האנגליות: «go to hell» / «screw you» / «piss off» / «damn you» / «you are scum» ⇒ UNKNOWN
«הודעה שלא זיהיתי» — בלי תג abusive, והתזכורות האוטומטיות לא נעצרות כמו בגסות.
בקרות: «fuck you» ⇒ ABUSIVE; «לך לעזאזל» ⇒ ABUSIVE.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

CASES = ["go to hell", "screw you", "piss off", "damn you"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="qqqqqqqqqqqqqqqqqqqqqqq: «go to hell» ⇒ UNKNOWN")
@pytest.mark.parametrize("text", CASES)
def test_english_abuse(text):
    d = _d(text)
    assert d.intent == Intent.ABUSIVE or "abusive" in d.tags, (d.intent, d.tags)


@pytest.mark.parametrize("text", ["fuck you", "לך לעזאזל"])
def test_control(text):
    assert _d(text).intent == Intent.ABUSIVE
