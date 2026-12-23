"""מבקר 769 · JJJJJJJJJJJJJJJJJJJJ 🟡: שאלה על אמצעי-תשלום לא-מקוון (מזומן/צ׳ק) ⇒ HOW_TO_PAY נקי + טיוטת קישור.

«do you take cash?», «אפשר לשלם במזומן?», «can I pay by check?», «אפשר בצ'ק?», «אפשר לשלם במזומן כשאגיע?» ⇒ HOW_TO_PAY,
Stop.NONE, טיוטה «אפשר לשלם (1,200 ₪) בקישור המאובטח: https://…» ולבעלים «שאל/ה איך משלמים — נשלח קישור תשלום».
הלקוח/ה שאל/ה שאלת כן/לא על אמצעי שהקישור **לא** עונה עליה (רק בעל העסק יודע אם מקבלים מזומן/צ׳ק); הכרטיס הגנרי לא
מסמן שיש שאלה פתוחה, והתזכורות ממשיכות. בקרות: «how can I pay?» / «can I pay online?» / «can I pay by card?»
⇒ HOW_TO_PAY (הקישור עונה).
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

OFFLINE = ["do you take cash?", "אפשר לשלם במזומן?", "can I pay by check?", "אפשר בצ'ק?", "אפשר לשלם במזומן כשאגיע?"]
ONLINE = ["how can I pay?", "can I pay online?", "can I pay by card?"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _flags_open_question(d):
    head = (d.owner_summary or "").split("ההודעה:")[0]
    return d.intent is not Intent.HOW_TO_PAY or any(w in head for w in ("מזומן", "צ'ק", "צ׳ק", "אמצעי"))


@pytest.mark.xfail(strict=True, reason="JJJJJJJJJJJJJJJJJJJJ: «do you take cash?» ⇒ HOW_TO_PAY + קישור, כרטיס גנרי")
@pytest.mark.parametrize("text", OFFLINE)
def test_offline_method_question_flagged(text):
    d = _d(text)
    assert _flags_open_question(d), (d.intent, d.owner_summary)


@pytest.mark.parametrize("text", ONLINE)
def test_control_online_how_to_pay(text):
    assert _d(text).intent is Intent.HOW_TO_PAY
