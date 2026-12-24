"""מבקר 804 · SSSSSSSSSSSSSSSSSSSSS 🔴: «הכסף הלך לחשבון של מישהו אחר» ⇒ WRONG_PERSON + PERMANENT (משפחת 797).

982 תיקן «I sent the check / the payment went to the wrong **address**» ⇒ PAID_CLAIM paid_wrong_account, אבל צורת «X הלך
לחשבון» לא: «הכסף הלך לחשבון של מישהו אחר» ⇒ WRONG_PERSON + Stop.PERMANENT (הגבייה נמחקת לצמיתות); «התשלום הלך
לחשבון שגוי» ⇒ DISPUTE; «ההעברה הלכה לחשבון הלא נכון» / «the payment / the transfer went to the wrong account» /
«the money went into the wrong account» ⇒ UNKNOWN (התזכורות ממשיכות למי שאומר/ת ששילם/ה).
בקרות: «העברתי לחשבון הלא נכון» / «ההעברה נכנסה לחשבון אחר» / «the payment went to the wrong address» ⇒ PAID_CLAIM.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

WENT = ["הכסף הלך לחשבון של מישהו אחר", "התשלום הלך לחשבון שגוי", "ההעברה הלכה לחשבון הלא נכון",
        "the payment went to the wrong account", "the transfer went to the wrong account"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="SSSSSSSSSSSSSSSSSSSSS: «הכסף הלך לחשבון של מישהו אחר» ⇒ WRONG_PERSON")
@pytest.mark.parametrize("text", WENT)
def test_went_to_wrong_account_is_paid_claim(text):
    d = _d(text)
    assert d.intent is Intent.PAID_CLAIM, (d.intent, d.stop)


@pytest.mark.parametrize("text", ["העברתי לחשבון הלא נכון", "ההעברה נכנסה לחשבון אחר",
                                  "the payment went to the wrong address"])
def test_control_paid_claim(text):
    assert _d(text).intent is Intent.PAID_CLAIM
