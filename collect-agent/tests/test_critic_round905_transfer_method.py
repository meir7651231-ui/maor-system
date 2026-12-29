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

# מנהל 1106: העברה בנקאית נסגרה (ה-xfail הוסר). ביט / פייפאל נשארים פתוחים — הכרעת מוצר 948 (דף התשלום עשוי להציע
# אותם; «אפשר לשלם בביט?» נעול כ«נשלח לבד» ב-test_mgr730) — ולכן ה-xfail עליהם נשאר, עם הסיבה.
TRANSFER = ["אפשר בהעברה בנקאית?", "can I pay by bank transfer?"]
WALLET = ["אפשר לשלם בביט?", "can I pay with paypal?"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", TRANSFER)
def test_transfer_method(text):
    d = _d(text)
    assert "offline_method_question" in d.tags, (d.intent, d.tags)


@pytest.mark.xfail(strict=True, reason="rrrrrrrrrrrrrrrrrrrrrrrr (חלק פתוח): ביט / פייפאל — הכרעת מוצר 948")
@pytest.mark.parametrize("text", WALLET)
def test_wallet_method(text):
    d = _d(text)
    assert "offline_method_question" in d.tags, (d.intent, d.tags)


@pytest.mark.parametrize("text", ["אפשר לשלם במזומן?", "can I pay by check?"])
def test_control(text):
    assert "offline_method_question" in _d(text).tags
