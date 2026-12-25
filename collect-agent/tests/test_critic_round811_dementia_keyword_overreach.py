"""מבקר 811 · ZZZZZZZZZZZZZZZZZZZZZ 🟠: רגרסיה מ-f1fc350c (מנהל 991) — מילת-מפתח דמנציה/אלצהיימר/בית-אבות ⇒ רגיש
גם בשלילה / בהקשר זר / עם הבטחה.

991 תיקן את 809 («she has Alzheimer's» ⇒ sensitive), אבל ההתאמה היא מילת-מפתח בלבד: «she doesn't have dementia, she
just forgot» / «היא לא בבית אבות, היא בחופש» (שלילה), «my dog has Alzheimer's», «I'm a nurse at a dementia ward»,
«I donate to the Alzheimer's foundation every month» ⇒ CANT_PAY + sensitive + השהיה עד 8.12 (30 יום, לפני: UNKNOWN).
והחמור: «my grandmother has dementia but I'll pay Friday» ⇒ CANT_PAY (לפני: PROMISE 13.11 + השהיה 14.11) — ההבטחה אבדה
והגבייה נדחית בחודש. בקרות: «she has Alzheimer's» / «היא בבית אבות» / «she has cancer» ⇒ sensitive.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

FALSE_POS = ["she doesn't have dementia, she just forgot", "היא לא בבית אבות, היא בחופש", "my dog has Alzheimer's",
             "I donate to the Alzheimer's foundation every month"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="ZZZZZZZZZZZZZZZZZZZZZ: «she doesn't have dementia» ⇒ sensitive")
@pytest.mark.parametrize("text", FALSE_POS)
def test_negated_or_unrelated_not_sensitive(text):
    assert "sensitive" not in _d(text).tags


@pytest.mark.xfail(strict=True, reason="ZZZZZZZZZZZZZZZZZZZZZ: «grandmother has dementia but I'll pay Friday» ⇒ אבד")
def test_kin_dementia_with_promise_keeps_date():
    d = _d("my grandmother has dementia but I'll pay Friday")
    assert d.intent is Intent.PROMISE and str(d.promise_date) == "2026-11-13", (d.intent, d.promise_date)


@pytest.mark.parametrize("text", ["she has Alzheimer's", "היא בבית אבות", "she has cancer"])
def test_control_sensitive(text):
    assert "sensitive" in _d(text).tags
