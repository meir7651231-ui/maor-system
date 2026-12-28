"""מבקר 888 · aaaaaaaaaaaaaaaaaaaaaaaa 🟡: «בדיוק» / «exactly» שובר את זיהוי שאלת-החיוב ⇒ UNKNOWN ❓.

תיקון 883 (461be499): «מה החיוב הזה?» / «על מה הכסף?» ⇒ COPY_REQUEST (תקין); «מה זה החיוב הזה?» ⇒ COPY_REQUEST (תקין);
«על מה בדיוק החיוב?» ⇒ COPY_REQUEST (תקין). אבל «בדיוק» בסוף המשפט: «מה החיוב הזה בדיוק?» / «מה זה החיוב הזה בדיוק?»
/ «על מה הכסף בדיוק?» ובאנגלית «what exactly is this charge?» ⇒ UNKNOWN — מילת-חיזוק אחת מבטלת את הזיהוי.
בקרות: «מה החיוב הזה?» ⇒ COPY_REQUEST; «על מה בדיוק החיוב?» ⇒ COPY_REQUEST.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

CASES = ["מה החיוב הזה בדיוק?", "מה זה החיוב הזה בדיוק?", "על מה הכסף בדיוק?", "what exactly is this charge?"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="aaaaaaaaaaaaaaaaaaaaaaaa: «מה החיוב הזה בדיוק?» ⇒ UNKNOWN")
@pytest.mark.parametrize("text", CASES)
def test_exactly_charge_question(text):
    d = _d(text)
    assert d.intent == Intent.COPY_REQUEST, (d.intent, d.tags)


@pytest.mark.parametrize("text", ["מה החיוב הזה?", "על מה בדיוק החיוב?"])
def test_control(text):
    assert _d(text).intent == Intent.COPY_REQUEST
