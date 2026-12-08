"""מבקר סבב 446 · DDDDDDDD ✓ (מנהל 690: עיתוי ⇒ לא מחלוקת) — תקיפת התיקון:
EEEEEEEE — עיתוי שמיד אחריו **שלילה גורפת** («ולא בעתיד», «וגם לא אחר כך», «ולא אהיה חייבת», «now or ever»,
«and never will», «not later, not ever») ⇒ UNKNOWN: לא מחלוקת, לא השהיה, לא כרטיס דחוף — אבל הלקוח מכחיש את החוב
לחלוטין. התואר «עכשיו/now/yet» נבלע כעיתוי והשלילה שאחריו לא נספרת כ«סיבה».
בעלים: גבי מנוע · `app/conversation.py` → `RX[Intent.DISPUTE]` / `_HE_OWE_TIMING` (+ שורה בטבלת העיתוי).
בקרות: «I don't owe it until next month» / «אני לא חייבת את הסכום הזה עכשיו» ⇒ לא מחלוקת; «…until you fix the invoice»
/ «…עד שתתקנו את החשבונית» / «זה לא שלי, זה של אחי» ⇒ מחלוקת.
"""
import pytest

from app.conversation import Intent, detect


@pytest.mark.xfail(strict=True, reason="EEEEEEEE: עיתוי + שלילה גורפת ⇒ unknown במקום מחלוקת")
@pytest.mark.parametrize("text", ["אני לא חייבת אותה עכשיו ולא בעתיד", "אני לא חייבת את זה עכשיו וגם לא אחר כך",
                                  "אני לא חייבת את זה עכשיו ולא אהיה חייבת", "I don't owe this now or ever",
                                  "I don't owe this now and never will", "I don't owe it now, not later, not ever"])
def test_timing_then_never_is_dispute(text):
    assert Intent.DISPUTE in detect(text)


@pytest.mark.parametrize("text", ["I don't owe it until next month", "אני לא חייבת את הסכום הזה עכשיו"])
def test_control_timing_not_dispute(text):
    assert Intent.DISPUTE not in detect(text)


@pytest.mark.parametrize("text", ["I don't owe this until you fix the invoice",
                                  "אני לא חייבת את זה עד שתתקנו את החשבונית",
                                  "זה לא שלי, זה של אחי", "החיוב לא שלי"])
def test_control_condition_or_reason_is_dispute(text):
    assert Intent.DISPUTE in detect(text)
