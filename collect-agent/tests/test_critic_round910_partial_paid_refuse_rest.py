"""מבקר 910 · wwwwwwwwwwwwwwwwwwwwwwww 🟠: «כבר שילמתי 500, לא אשלם את השאר» ⇒ DISPUTE בלי תיעוד התשלום החלקי.

«שילמתי 500» / «I paid 500 already» / «כבר שילמתי חצי» ⇒ PAID_CLAIM + partial «טוען/ת ששילם/ה חלק (500 ₪) — לבדוק
ולעדכן יתרה» (תקין); תיקון 909 (970bff97): «לא אשלם, כבר שילמתי» ⇒ PAID_CLAIM (תקין). אבל תשלום-חלקי + סירוב ליתרה:
«כבר שילמתי 500, לא אשלם את השאר» / «I already paid 500, I won't pay the rest» / «לא אשלם עוד, כבר שילמתי חצי» /
«I won't pay more, I already paid half» ⇒ DISPUTE «🔴 חולק/ת על החוב» בלי partial — הבעלים לא יודע שנטען תשלום של
500 ₪ שצריך לבדוק ולקזז מהיתרה.
בקרות: «שילמתי 500» / «I already paid half» ⇒ partial.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

CASES = ["כבר שילמתי 500, לא אשלם את השאר", "I already paid 500, I won't pay the rest", "לא אשלם עוד, כבר שילמתי חצי",
         "I won't pay more, I already paid half"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="wwwwwwwwwwwwwwwwwwwwwwww: partial paid + refuse rest ⇒ DISPUTE without partial")
@pytest.mark.parametrize("text", CASES)
def test_partial_paid_refuse_rest(text):
    d = _d(text)
    assert "partial" in d.tags, (d.intent, d.tags)


@pytest.mark.parametrize("text", ["שילמתי 500", "I already paid half"])
def test_control(text):
    assert "partial" in _d(text).tags
