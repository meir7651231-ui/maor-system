"""מבקר 795 · JJJJJJJJJJJJJJJJJJJJJ 🟠: «לא אשלם היום, אולי מחר» ⇒ 🔴 DISPUTE — דחייה מסויגת נקראת כמחלוקת על החוב.

517e9800 (מנהל 974) סגר «לא אשלם היום, אשלם מחר» ⇒ PROMISE 9.11, אבל דחייה בלי התחייבות מתויגת «🔴 חולק/ת על החוב»:
«לא אשלם היום, אולי מחר», «I won't pay today, maybe tomorrow», «לא אשלם היום, מחר נדבר», «I won't pay today, we'll talk
tomorrow». אין כאן מחלוקת על החוב — רק דחייה. קיים לפני 974 (worktree 517e9800^). בקרות: «I can't pay today, maybe
tomorrow» ⇒ CANT_PAY; «לא אשלם בכלל» / «I won't pay» / «לא אשלם היום וגם לא מחר» ⇒ DISPUTE.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

DEFER = ["לא אשלם היום, אולי מחר", "I won't pay today, maybe tomorrow", "לא אשלם היום, מחר נדבר",
         "I won't pay today, we'll talk tomorrow"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="JJJJJJJJJJJJJJJJJJJJJ: «לא אשלם היום, אולי מחר» ⇒ DISPUTE")
@pytest.mark.parametrize("text", DEFER)
def test_deferral_not_dispute(text):
    assert _d(text).intent is not Intent.DISPUTE


def test_control_cant_today_maybe():
    assert _d("I can't pay today, maybe tomorrow").intent is Intent.CANT_PAY


@pytest.mark.parametrize("text", ["לא אשלם בכלל", "I won't pay", "לא אשלם היום וגם לא מחר"])
def test_control_refusal_dispute(text):
    assert _d(text).intent is Intent.DISPUTE
