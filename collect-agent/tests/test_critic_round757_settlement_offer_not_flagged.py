"""מבקר 757 · XXXXXXXXXXXXXXXXXXX 🟠: הצעת-פשרה על סכום נמוך מהיתרה ⇒ בלי `conditional_discount`.

היתרה 1,200 ₪. «אשלם 1000 אם תוותרו על השאר» / «I'll pay 1000 if you waive the rest» ⇒ PROMISE + `conditional_discount`
+ כרטיס «מוכן/ה לשלם בתנאי של הנחה/ויתור… לא אישרת» (תקין). אבל אותה הצעה בלי המילה «תוותרו»:
- «אשלם 1000 ונסגור» / «אשלם 1000 ונגמור עם זה» ⇒ PROMISE «אמר/ה שישלם/תשלם (בלי תאריך)» — הסכום 1,000 נעלם מהתקציר
  וההצעה נרשמת כהבטחה לשלם את הכול;
- «let's settle for 1000», «בואו נסגור על 1000», «I can only pay 1000 total», «אני מוכנה לשלם 1000 בסך הכל»,
  «would you accept 1000?», «תסכימו ל-1000?», «1000 וזהו» ⇒ UNKNOWN + Stop.NONE — התזכורות ממשיכות על 1,200 ₪
  ללקוח/ה שמחכה לתשובה על הצעת-פשרה.
"""
import pytest

from app.conversation import Stop, respond
from evals.harness import build_ctx

SETTLE = ["אשלם 1000 ונסגור", "אשלם 1000 ונגמור עם זה", "let's settle for 1000", "בואו נסגור על 1000",
          "I can only pay 1000 total", "אני מוכנה לשלם 1000 בסך הכל", "would you accept 1000?", "תסכימו ל-1000?",
          "1000 וזהו"]
CONTROLS = ["אשלם 1000 אם תוותרו על השאר", "I'll pay 1000 if you waive the rest"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="XXXXXXXXXXXXXXXXXXX: «אשלם 1000 ונסגור» ⇒ הבטחה בלי תאריך")
@pytest.mark.parametrize("text", SETTLE)
def test_settlement_offer_flagged(text):
    d = _d(text)
    assert d.stop is not Stop.NONE and "conditional_discount" in d.tags, (d.intent, d.tags)


@pytest.mark.parametrize("text", CONTROLS)
def test_control_waive_rest_flagged(text):
    d = _d(text)
    assert d.stop is not Stop.NONE and "conditional_discount" in d.tags
