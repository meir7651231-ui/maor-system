"""מבקר 904 · qqqqqqqqqqqqqqqqqqqqqqqq 🟠: «not paying online, can I pay cash?» ⇒ קישור / DISPUTE.

«can I pay cash?» / «can I pay by check?» / «אפשר לשלם במזומן?» ⇒ HOW_TO_PAY + offline_method_question (תקין — הבעלים
רואה «שאל/ה אם אפשר לשלם במזומן... רק אתם יודעים»). אבל כשהלקוח קודם דוחה את האונליין: «not paying online, can I pay
cash?» / «I don't trust links, can I pay by bank transfer?» ⇒ «נשלח קישור תשלום» (שולחים בדיוק את מה שסירב לו);
«I won't pay online, can I pay cash?» / «לא אשלם באינטרנט, אפשר במזומן?» ⇒ DISPUTE «🔴 חולק/ת על החוב».
בקרות: «can I pay cash?» / «can I pay by check?» ⇒ offline_method_question.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

CASES = ["not paying online, can I pay cash?", "I don't trust links, can I pay by bank transfer?",
         "I won't pay online, can I pay cash?", "לא אשלם באינטרנט, אפשר במזומן?"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _ok(d):
    return d.intent != Intent.DISPUTE and "offline_method_question" in d.tags


@pytest.mark.xfail(strict=True, reason="qqqqqqqqqqqqqqqqqqqqqqqq: not paying online + cash ⇒ link/DISPUTE")
@pytest.mark.parametrize("text", CASES)
def test_refuse_online_ask_offline(text):
    d = _d(text)
    assert _ok(d), (d.intent, d.tags)


@pytest.mark.parametrize("text", ["can I pay cash?", "can I pay by check?"])
def test_control(text):
    assert _ok(_d(text))
