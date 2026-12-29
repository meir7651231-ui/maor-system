"""מבקר 911 · xxxxxxxxxxxxxxxxxxxxxxxx 🟠: «שילמתי 500, את השאר לא אשלם» ⇒ DISPUTE בלי partial.

תיקון 910 (d9545c47): «כבר שילמתי 500, לא אשלם את השאר» / «שילמתי 300 ועוד 200, לא אשלם יותר» ⇒ DISPUTE + partial
«טוען/ת גם ששילם/ה חלק (500 ₪) — לבדוק ולעדכן יתרה» (תקין). אבל וריאנטים קרובים מאבדים את החלקי: «שילמתי 500, את השאר
לא אשלם» (סדר הפוך) / «שילמתי 500 אבל לא אשלם את השאר כי השירות היה גרוע» (נימוק) / «I paid 500 but I won't pay the
rest, the service was bad» / «I paid $500, I won't pay the rest» (סימן דולר) ⇒ DISPUTE בלי partial ובלי הסכום.
בקרות: «כבר שילמתי 500, לא אשלם את השאר» / «I already paid 500, I won't pay the rest» ⇒ partial.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

CASES = ["שילמתי 500, את השאר לא אשלם", "שילמתי 500 אבל לא אשלם את השאר כי השירות היה גרוע",
         "I paid 500 but I won't pay the rest, the service was bad", "I paid $500, I won't pay the rest"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="xxxxxxxxxxxxxxxxxxxxxxxx: partial + refuse-rest variants lose partial")
@pytest.mark.parametrize("text", CASES)
def test_partial_refuse_variants(text):
    d = _d(text)
    assert "partial" in d.tags, (d.intent, d.tags)


@pytest.mark.parametrize("text", ["כבר שילמתי 500, לא אשלם את השאר", "I already paid 500, I won't pay the rest"])
def test_control(text):
    assert "partial" in _d(text).tags
