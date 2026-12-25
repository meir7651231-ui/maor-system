"""מבקר 821 · JJJJJJJJJJJJJJJJJJJJJJ 🟠: שארית 2d8bd2f5 (מנהל 1002) — הכחשת-סירוב בגוף שלישי + הבטחה ⇒ מועד אבד.

1002 תיקן «I didn't refuse to pay, I'll pay Friday» ⇒ PROMISE 13.11. אבל קרוב/ה שעונה בשם החייב/ת:
«She didn't refuse to pay, she'll pay Friday» / «My wife didn't refuse to pay, she'll pay Friday» /
«he never said he won't
pay, he'll pay Friday» ⇒ 🔴 DISPUTE; ובעברית «היא לא סירבה לשלם, היא תשלם ביום שישי» / «אשתי לא אמרה שלא תשלם, היא
תשלם ביום שישי» ⇒ UNKNOWN — המועד אבד. קיים לפני 1002. בקרות: «she never refused to pay, she'll pay Friday» /
«she'll pay Friday» ⇒ PROMISE 13.11.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

CASES = ["She didn't refuse to pay, she'll pay Friday", "he never said he won't pay, he'll pay Friday",
         "היא לא סירבה לשלם, היא תשלם ביום שישי", "אשתי לא אמרה שלא תשלם, היא תשלם ביום שישי"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="JJJJJJJJJJJJJJJJJJJJJJ: «She didn't refuse to pay» ⇒ DISPUTE")
@pytest.mark.parametrize("text", CASES)
def test_third_person_negated_refusal_keeps_date(text):
    d = _d(text)
    assert str(d.promise_date) == "2026-11-13", (d.intent, d.promise_date)


@pytest.mark.parametrize("text", ["she never refused to pay, she'll pay Friday", "she'll pay Friday"])
def test_control_promise(text):
    assert str(_d(text).promise_date) == "2026-11-13"
