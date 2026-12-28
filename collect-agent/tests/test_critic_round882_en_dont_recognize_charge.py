"""מבקר 882 · ttttttttttttttttttttttt 🟠: «I don't recognize this charge» ⇒ UNKNOWN ❓ (בעברית ⇒ DISPUTE מוגן).

«לא מכיר את החיוב הזה» / «אני לא מכירה את החוב הזה» ⇒ DISPUTE + protective_floor (תקין); «this is not my
debt» / «I don't owe you anything» ⇒ DISPUTE (תקין). אבל המקבילה האנגלית של אי-הכרת-החיוב: «I don't recognize
this charge» / «I don't recognize this debt» / «I do not recognize this invoice» / «never heard of this charge» ⇒
UNKNOWN — בלי כרטיס מחלוקת ובלי השהיית התזכורות, ולקוח שאולי נפל קורבן לטעות / התחזות ממשיך לקבל תזכורות.
בקרות: «לא מכיר את החיוב הזה» ⇒ DISPUTE; «this is not my debt» ⇒ DISPUTE.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

CASES = ["I don't recognize this charge", "I don't recognize this debt", "I do not recognize this invoice",
         "never heard of this charge"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="ttttttttttttttttttttttt: «I don't recognize this charge» ⇒ UNKNOWN")
@pytest.mark.parametrize("text", CASES)
def test_en_dont_recognize_is_dispute(text):
    d = _d(text)
    assert d.intent == Intent.DISPUTE, (d.intent, d.tags)


@pytest.mark.parametrize("text", ["לא מכיר את החיוב הזה", "this is not my debt"])
def test_control(text):
    assert _d(text).intent == Intent.DISPUTE
