"""מבקר 798 · MMMMMMMMMMMMMMMMMMMMM 🟠: «you should have received the check on Thursday» ⇒ UNKNOWN — עבר-מודאלי.

16da4e0a (מנהל 977) הוסיף «you should receive the check on Thursday» ⇒ PROMISE 12.11 (עתיד), אבל הצורה העברית/אנגלית
של «היה אמור כבר להגיע» — כלומר שולם, תבדקו — לא מזוהה: «you should have received the check on Thursday», «you should
have received the transfer yesterday», «you should have the money by now», «הצ'ק היה אמור להגיע אליכם אתמול», «ההעברה
הייתה אמורה להיכנס אתמול», «הכסף אמור להיות אצלכם כבר» ⇒ «❓ לא זיהיתי», Stop.NONE — התזכורות ממשיכות.
בקרות: «הצ'ק כבר אצלכם» / «the check already arrived» ⇒ PAID_CLAIM;
«you should receive the check on Thursday» ⇒ PROMISE.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

SHOULD_HAVE = ["you should have received the check on Thursday", "you should have the money by now",
               "הצ'ק היה אמור להגיע אליכם אתמול", "הכסף אמור להיות אצלכם כבר"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="MMMMMMMMMMMMMMMMMMMMM: «you should have received the check» ⇒ UNKNOWN")
@pytest.mark.parametrize("text", SHOULD_HAVE)
def test_should_have_received_is_paid_claim(text):
    assert _d(text).intent is Intent.PAID_CLAIM


@pytest.mark.parametrize("text", ["הצ'ק כבר אצלכם", "the check already arrived"])
def test_control_paid_claim(text):
    assert _d(text).intent is Intent.PAID_CLAIM


def test_control_future_promise():
    d = _d("you should receive the check on Thursday")
    assert d.intent is Intent.PROMISE and str(d.promise_date) == "2026-11-12"
