"""מבקר 905 · rrrrrrrrrrrrrrrrrrrrrrrr 🟠: «אפשר בהעברה בנקאית?» / «אפשר לשלם בביט?» ⇒ קישור בלי סימון.

«אפשר לשלם במזומן?» / «אפשר לשלם בצ'ק?» / «can I pay by check?» ⇒ offline_method_question (תקין — הבעלים רואה «שאל/ה אם
אפשר לשלם ב… — על האמצעי הזה לא עניתי, רק אתם יודעים»). אבל אמצעים חלופיים אחרים: «אפשר בהעברה בנקאית?» / «can I pay
by bank transfer?» / «אפשר לשלם בביט?» / «can I pay with paypal?» (וגם «אפשר בפייבוקס?», «can I pay by wire transfer?»,
«מה מספר החשבון שלכם?») ⇒ HOW_TO_PAY «נשלח קישור» — הבעלים לא יודע שנשאלה שאלה על אמצעי שרק הוא יכול לאשר.
בקרות: «אפשר לשלם במזומן?» / «can I pay by check?» ⇒ offline_method_question.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

CASES = ["אפשר בהעברה בנקאית?", "can I pay by bank transfer?", "אפשר לשלם בביט?", "can I pay with paypal?"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="rrrrrrrrrrrrrrrrrrrrrrrr: «אפשר בהעברה בנקאית?» ⇒ קישור בלי לשאול")
@pytest.mark.parametrize("text", CASES)
def test_transfer_method(text):
    d = _d(text)
    assert "offline_method_question" in d.tags, (d.intent, d.tags)


@pytest.mark.parametrize("text", ["אפשר לשלם במזומן?", "can I pay by check?"])
def test_control(text):
    assert "offline_method_question" in _d(text).tags
