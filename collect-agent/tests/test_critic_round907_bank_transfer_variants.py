"""מבקר 907 · tttttttttttttttttttttttt 🟠: «אפשר להעביר לחשבון הבנק שלכם?» ⇒ UNKNOWN / קישור.

תיקון 905 (94b77839, חלקי): «אפשר בהעברה בנקאית?» / «can I pay by bank transfer?» / «what's your account number?» /
«I'd like to pay by bank transfer» ⇒ offline_method_question «שאל/ה אם אפשר לשלם בהעברה בנקאית» (תקין). אבל ניסוחים
אחרים של אותה בקשה: «אפשר להעביר לחשבון הבנק שלכם?» / «אני רוצה להעביר בהעברה בנקאית» / «can I wire the money?» ⇒
UNKNOWN «לא זיהיתי»; «send me your bank details» / «תשלחו לי פרטי חשבון בנק» ⇒ «נשלח קישור תשלום» — הבעלים לא יודע
שהלקוח מבקש פרטי חשבון.
בקרות: «אפשר בהעברה בנקאית?» / «what's your account number?» ⇒ offline_method_question.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

CASES = ["אפשר להעביר לחשבון הבנק שלכם?", "אני רוצה להעביר בהעברה בנקאית", "can I wire the money?",
         "send me your bank details"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="tttttttttttttttttttttttt: «אפשר להעביר לחשבון הבנק שלכם?» ⇒ UNKNOWN / קישור")
@pytest.mark.parametrize("text", CASES)
def test_bank_transfer_variants(text):
    d = _d(text)
    assert "offline_method_question" in d.tags, (d.intent, d.tags)


@pytest.mark.parametrize("text", ["אפשר בהעברה בנקאית?", "what's your account number?"])
def test_control(text):
    assert "offline_method_question" in _d(text).tags
