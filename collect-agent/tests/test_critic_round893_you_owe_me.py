"""מבקר 893 · ffffffffffffffffffffffff 🔴: «אתם חייבים לי כסף» ⇒ CANT_PAY + טיוטת פריסה; «you owe me money» ⇒ UNKNOWN.

«מגיע לי החזר» / «מתי תחזירו לי את הכסף?» / «when will you refund me?» / «I want a refund» ⇒ DISPUTE (תקין —
הלקוח טוען שהעסק חייב לו). אבל טענת-חוב-הפוכה בלשון «חייבים לי»: «אתם חייבים לי כסף» ⇒ CANT_PAY «סיפר/ה על קושי.
טיוטת הצעה: 3 תשלומים חודשיים של 400 ₪» — הסוכן מציע ללקוח פריסה על חוב שהלקוח טוען שהעסק חייב לו; «אתם חייבים לי
300 שקל» / «החברה חייבת לי כסף» / «you owe me money» ⇒ UNKNOWN — בלי מחלוקת ובלי השהיה.
בקרות: «מגיע לי החזר» ⇒ DISPUTE; «when will you refund me?» ⇒ DISPUTE.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

CASES = ["אתם חייבים לי כסף", "אתם חייבים לי 300 שקל", "החברה חייבת לי כסף", "you owe me money"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="ffffffffffffffffffffffff: «אתם חייבים לי כסף» ⇒ CANT_PAY / UNKNOWN")
@pytest.mark.parametrize("text", CASES)
def test_you_owe_me(text):
    d = _d(text)
    assert d.intent == Intent.DISPUTE, (d.intent, d.tags)


@pytest.mark.parametrize("text", ["מגיע לי החזר", "when will you refund me?"])
def test_control(text):
    assert _d(text).intent == Intent.DISPUTE
