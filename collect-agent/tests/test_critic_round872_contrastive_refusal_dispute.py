"""מבקר 872 · jjjjjjjjjjjjjjjjjjjjjjj 🔴: «לא אשלם X, אשלם Y מחר» (שלילת-אופן + הבטחה) ⇒ DISPUTE «חולק/ת על החוב».

«לא אשלם היום, אשלם מחר» ⇒ PROMISE 9.11 (תקין). אבל כשהשלילה היא על אמצעי/אופן/חלקיות והמשפט ממשיך בהבטחה מלאה:
«לא אשלם באשראי, אשלם מחר בהעברה» / «לא אשלם בצ'ק, אשלם מחר במזומן» / «לא אשלם רק חלק, אשלם הכל מחר» / «לא אשלם
בתשלומים, אשלם הכל מחר» ⇒ DISPUTE 🔴 «דנה כהן חולק/ת על החוב», התזכורות הושהו — לקוח שמבטיח לשלם הכול מחר מסומן
כמתכחש, והבעלים מקבל כרטיס מחלוקת במקום הבטחה.
בקרות: «לא אשלם היום, אשלם מחר» ⇒ PROMISE; «לא אשלם כלום» ⇒ DISPUTE.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

CASES = ["לא אשלם באשראי, אשלם מחר בהעברה", "לא אשלם בצ'ק, אשלם מחר במזומן",
         "לא אשלם רק חלק, אשלם הכל מחר", "לא אשלם בתשלומים, אשלם הכל מחר"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="jjjjjjjjjjjjjjjjjjjjjjj: «לא אשלם באשראי, אשלם מחר בהעברה» ⇒ DISPUTE")
@pytest.mark.parametrize("text", CASES)
def test_contrastive_refusal_is_promise(text):
    d = _d(text)
    assert d.intent == Intent.PROMISE and d.promise_date is not None, (d.intent, d.tags)


def test_control_promise():
    d = _d("לא אשלם היום, אשלם מחר")
    assert d.intent == Intent.PROMISE


def test_control_dispute():
    assert _d("לא אשלם כלום").intent == Intent.DISPUTE
