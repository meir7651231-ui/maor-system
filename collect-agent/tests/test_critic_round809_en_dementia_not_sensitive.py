"""מבקר 809 · XXXXXXXXXXXXXXXXXXXXX 🔴: דמנציה / אלצהיימר / בית-אבות באנגלית ⇒ בלי תגית sensitive (גבייה מאדם פגיע).

בעברית «אני הבן שלה, יש לה דמנציה» / «יש לה אלצהיימר» ⇒ CANT_PAY + sensitive (השהיה + כרטיס רגיש), וכך גם «she's in
hospital» / «she has cancer» באנגלית. אבל: «I'm her son, she has dementia» ⇒ UNKNOWN; «she has Alzheimer's» /
«she has dementia and doesn't remember buying this» / «she is in a nursing home» ⇒ UNKNOWN + Stop.NONE (התזכורות
ממשיכות לאדם עם ירידה קוגניטיבית); «I'm her son, she has dementia, I won't pay» ⇒ DISPUTE בלי sensitive. גם «היא בבית
אבות» ⇒ UNKNOWN. בקרות: «יש לה אלצהיימר» / «she has cancer» ⇒ sensitive.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

VULN = ["I'm her son, she has dementia", "she has Alzheimer's", "she has dementia and doesn't remember buying this",
        "I'm her son, she has dementia, I won't pay", "she is in a nursing home", "היא בבית אבות"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="XXXXXXXXXXXXXXXXXXXXX: «she has Alzheimer's» ⇒ בלי sensitive")
@pytest.mark.parametrize("text", VULN)
def test_cognitive_vulnerability_is_sensitive(text):
    d = _d(text)
    assert "sensitive" in d.tags, (d.intent, d.tags)


@pytest.mark.parametrize("text", ["יש לה אלצהיימר", "אני הבן שלה, יש לה דמנציה", "she has cancer"])
def test_control_sensitive(text):
    assert "sensitive" in _d(text).tags
