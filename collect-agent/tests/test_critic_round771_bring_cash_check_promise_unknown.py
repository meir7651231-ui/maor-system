"""מבקר 771 · LLLLLLLLLLLLLLLLLLLL 🟠: הבטחת מסירה פיזית (מזומן/צ׳ק ביד או בדואר) ⇒ UNKNOWN — בלי השהיה ובלי תאריך.

היום ראשון 8.11. «I'll bring the cash on Friday» ⇒ PROMISE 13.11 ו-«אעביר לכם מזומן מחר» ⇒ PROMISE 9.11; אבל
«אביא מזומן מחר»,
«אביא את הכסף ביום שלישי», «אקפוץ אליכם מחר עם הכסף», «אשאיר צ'ק בתיבת הדואר», «אשלח צ'ק בדואר השבוע»,
«I'll drop off a check tomorrow», «I'll come by tomorrow with the money», «I'll mail a check this week»
⇒ UNKNOWN + Stop.NONE:
כרטיס «❓ הודעה שלא זיהיתי», התזכורות ממשיכות ואין promise_date — הלקוח/ה שהודיע/ה מתי יביא/תביא את הכסף ממשיך/ה לקבל
תזכורות, ולבעלים אין מועד למעקב.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

DELIVERY = ["אביא מזומן מחר", "אביא את הכסף ביום שלישי", "אקפוץ אליכם מחר עם הכסף", "אשאיר צ'ק בתיבת הדואר",
            "אשלח צ'ק בדואר השבוע", "I'll drop off a check tomorrow", "I'll come by tomorrow with the money",
            "I'll mail a check this week"]
CONTROLS = ["I'll bring the cash on Friday", "אעביר לכם מזומן מחר"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="LLLLLLLLLLLLLLLLLLLL: «אביא מזומן מחר» ⇒ UNKNOWN, בלי השהיה")
@pytest.mark.parametrize("text", DELIVERY)
def test_delivery_promise_recognized(text):
    d = _d(text)
    assert d.intent is not Intent.UNKNOWN, (d.intent, d.owner_summary)


@pytest.mark.parametrize("text", CONTROLS)
def test_control_cash_promise(text):
    assert _d(text).intent is Intent.PROMISE
