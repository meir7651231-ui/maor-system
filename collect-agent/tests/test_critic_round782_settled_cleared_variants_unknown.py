"""מבקר 782 · WWWWWWWWWWWWWWWWWWWW 🟠: ניסוחי «החוב סגור / הוסדר» ⇒ UNKNOWN — תזכורות ממשיכות למי שטוען/ת ששילם/ה.

«I settled it» / «I settled the bill yesterday» / «סגרתי את החוב» ⇒ PAID_CLAIM + השהיה (תקין); אבל
«I cleared the balance», «the balance is cleared», «it's settled», «החוב סגור», «הסדרתי את זה» ⇒ UNKNOWN + Stop.NONE:
כרטיס «❓ הודעה שלא זיהיתי» והתזכורות ממשיכות — לקוח/ה שמודיע/ה שהחוב נסגר ממשיך/ה לקבל תזכורות תשלום.
(«I took care of it» / «טיפלתי בזה» — עמומים, לא נכללו.)
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

CLEARED = ["I cleared the balance", "the balance is cleared", "it's settled", "החוב סגור", "הסדרתי את זה"]
CONTROLS = ["I settled it", "סגרתי את החוב"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="WWWWWWWWWWWWWWWWWWWW: «the balance is cleared» ⇒ UNKNOWN")
@pytest.mark.parametrize("text", CLEARED)
def test_cleared_settled_is_paid_claim(text):
    d = _d(text)
    assert d.intent is Intent.PAID_CLAIM, (d.intent, d.stop)


@pytest.mark.parametrize("text", CONTROLS)
def test_control_settled_paid_claim(text):
    assert _d(text).intent is Intent.PAID_CLAIM
