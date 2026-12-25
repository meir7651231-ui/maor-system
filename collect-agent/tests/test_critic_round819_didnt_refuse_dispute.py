"""מבקר 819 · HHHHHHHHHHHHHHHHHHHHHH 🟠: «I didn't refuse to pay» + הבטחה ⇒ 🔴 DISPUTE (התרעת-שווא, המועד אבד).

«I didn't refuse to pay, I'll pay Friday» / «I didn't refuse to pay, give me until Friday» ⇒ DISPUTE — אבל
«I never refused to pay, I'll pay Friday» / «I haven't refused to pay, I'll pay Friday»
⇒ PROMISE 13.11. רק צורת «didn't refuse» נקראת כסירוב. ועוד: «I never refused to pay, give me a week» ⇒ UNKNOWN.
קיים לפני 8afa467f (מנהל 1000). בקרות: «I never refused to pay, I'll pay Friday» ⇒ 13.11; «I refuse to pay» ⇒ DISPUTE.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

CASES = ["I didn't refuse to pay, I'll pay Friday", "I didn't refuse to pay, give me until Friday"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", CASES)
def test_didnt_refuse_promise_keeps_date(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and str(d.promise_date) == "2026-11-13", (d.intent, d.promise_date)


@pytest.mark.parametrize("text", ["I never refused to pay, I'll pay Friday", "לא סירבתי לשלם, אשלם ביום שישי"])
def test_control_promise(text):
    assert str(_d(text).promise_date) == "2026-11-13"


def test_control_dispute():
    assert _d("I refuse to pay").intent is Intent.DISPUTE


# מנהל 1002 — נסגר. ללא שינוי: שאר ההודעה מחלוקת / גוף שלישי.
@pytest.mark.parametrize("text", ["I didn't refuse to pay, the invoice is wrong",
                                  "she didn't refuse to pay, I refuse to pay"])
def test_still_dispute(text):
    assert _d(text).intent is Intent.DISPUTE
