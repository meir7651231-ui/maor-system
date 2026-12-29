"""מבקר 908 · uuuuuuuuuuuuuuuuuuuuuuuu 🔴: «לא אשלם באינטרנט, כבר שילמתי במזומן» ⇒ DISPUTE במקום טענת-תשלום.

«כבר שילמתי במזומן» / «I already paid in cash» / «not paying online, already paid» / «I don't pay online, I paid cash
yesterday» ⇒ PAID_CLAIM «טוען/ת ששילם/ה — הושהו עד שתבדקו» (תקין). אבל עם «won't / לא אשלם» לפני הטענה: «לא אשלם
באינטרנט, כבר שילמתי במזומן» / «I won't pay online, I already paid in cash» / «לא אשלם בקישור, כבר העברתי» / «I won't
pay online, I paid by bank transfer yesterday» ⇒ DISPUTE «🔴 חולק/ת על החוב» — הבעלים לא מתבקש לבדוק תשלום שנעשה.
בקרות: «not paying online, already paid» / «I don't pay online, I paid cash yesterday» ⇒ PAID_CLAIM.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

CASES = ["לא אשלם באינטרנט, כבר שילמתי במזומן", "I won't pay online, I already paid in cash",
         "לא אשלם בקישור, כבר העברתי", "I won't pay online, I paid by bank transfer yesterday"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="uuuuuuuuuuuuuuuuuuuuuuuu: won't pay online + already paid ⇒ DISPUTE")
@pytest.mark.parametrize("text", CASES)
def test_refuse_online_already_paid(text):
    d = _d(text)
    assert d.intent == Intent.PAID_CLAIM, (d.intent, d.tags)


@pytest.mark.parametrize("text", ["not paying online, already paid", "I don't pay online, I paid cash yesterday"])
def test_control(text):
    assert _d(text).intent == Intent.PAID_CLAIM
