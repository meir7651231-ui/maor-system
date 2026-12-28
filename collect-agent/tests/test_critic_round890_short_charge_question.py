"""מבקר 890 · cccccccccccccccccccccccc 🟡: «מה החיוב?» / «מה החוב?» / «show me what I owe» ⇒ UNKNOWN ❓.

תיקון 888 (6f2fa0bb): «מה החיוב הזה בדיוק?» / «what exactly is this charge?» ⇒ COPY_REQUEST (תקין); «מה החיוב
הזה?» ⇒ COPY_REQUEST (תקין); «what do I owe?» / «כמה אני חייב?» ⇒ HOW_TO_PAY עם הסכום (תקין). אבל הצורה הקצרה
בלי «הזה» ובקשת-הצגה: «מה החיוב?» / «מה החוב?» / «show me what I owe» / «tell me what I owe» ⇒ UNKNOWN — הלקוח
ששואל מה הוא חייב לא מקבל לא את הסכום ולא את הפירוט.
בקרות: «what do I owe?» ⇒ HOW_TO_PAY; «מה החיוב הזה?» ⇒ COPY_REQUEST.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

CASES = ["מה החיוב?", "מה החוב?", "show me what I owe", "tell me what I owe"]
OK = (Intent.COPY_REQUEST, Intent.HOW_TO_PAY)


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="cccccccccccccccccccccccc: «מה החיוב?» / «show me what I owe» ⇒ UNKNOWN")
@pytest.mark.parametrize("text", CASES)
def test_short_charge_question(text):
    d = _d(text)
    assert d.intent in OK, (d.intent, d.tags)


@pytest.mark.parametrize("text", ["what do I owe?", "מה החיוב הזה?"])
def test_control(text):
    assert _d(text).intent in OK
