"""מבקר 794 · IIIIIIIIIIIIIIIIIIIII 🟠: «הצ'ק כבר אצלכם» / «ההעברה כבר נכנסה» ⇒ UNKNOWN — תזכורות ממשיכות.

4447995b (מנהל 973) הוסיף «הצ'ק יגיע מחר» ⇒ PROMISE (עתיד), אבל זמן-עבר של הגעת-תשלום לא מזוהה: «הצ'ק כבר הגיע אליכם»,
«הצ'ק כבר אצלכם», «ההעברה כבר נכנסה», «הצ'ק הגיע אליכם אתמול», «the check already arrived», «you already got the check»,
«the money already arrived» ⇒ «❓ לא זיהיתי», Stop.NONE — הלקוח/ה אומר/ת ששילם/ה וממשיך/ה לקבל תזכורות.
בקרות: «הכסף כבר אצלכם» / «the transfer already went through» ⇒ PAID_CLAIM.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

ARRIVED = ["הצ'ק כבר אצלכם", "ההעברה כבר נכנסה", "הצ'ק הגיע אליכם אתמול", "the check already arrived",
           "you already got the check"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="IIIIIIIIIIIIIIIIIIIII: «הצ'ק כבר אצלכם» ⇒ UNKNOWN")
@pytest.mark.parametrize("text", ARRIVED)
def test_payment_already_arrived_is_paid_claim(text):
    assert _d(text).intent is Intent.PAID_CLAIM


@pytest.mark.parametrize("text", ["הכסף כבר אצלכם", "the transfer already went through"])
def test_control_paid_claim(text):
    assert _d(text).intent is Intent.PAID_CLAIM


@pytest.mark.parametrize("text", ["הצ'ק לא יגיע מחר", "you won't get the check Friday"])
def test_control_negated_future_not_paid(text):
    assert _d(text).intent is not Intent.PAID_CLAIM
