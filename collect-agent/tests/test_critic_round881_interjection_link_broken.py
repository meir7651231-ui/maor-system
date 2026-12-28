"""מבקר 881 · sssssssssssssssssssssss 🟡: קריאת-ביניים לפני «the link is not working» ⇒ UNKNOWN ❓.

«the link does not work» / «the link is not working» / «link not working» / «הקישור לא עובד» ⇒ HOW_TO_PAY
payment_failed (תקין); «damn it, payment failed» ⇒ payment_failed (תקין). אבל עם קריאת-ביניים לפני תיאור-הקישור:
«damn, the link is not working» / «damn it, the link does not work» / «ugh, the link does not work» / «oh no, the link
is not working» ⇒ UNKNOWN — הלקוח שמנסה לשלם ונתקע לא מקבל קישור חלופי. (תיקון 879 זיהה «go to hell» / «damn you»
כגסות, והשאיר «damn» כמילת-פתיחה לא-גסה — תקין.)
בקרות: «the link does not work» ⇒ payment_failed; «damn it, payment failed» ⇒ payment_failed.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

CASES = ["damn, the link is not working", "damn it, the link does not work", "ugh, the link does not work",
         "oh no, the link is not working"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="sssssssssssssssssssssss: «damn, the link is not working» ⇒ UNKNOWN")
@pytest.mark.parametrize("text", CASES)
def test_interjection_link_broken(text):
    d = _d(text)
    assert "payment_failed" in d.tags, (d.intent, d.tags)


@pytest.mark.parametrize("text", ["the link does not work", "damn it, payment failed"])
def test_control(text):
    assert "payment_failed" in _d(text).tags
