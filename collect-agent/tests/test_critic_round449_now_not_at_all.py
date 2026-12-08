"""מבקר סבב 449 · FFFFFFFF ✓ (מנהל 694: עיתוי קרוב ⇒ לא מחלוקת) — תקיפת התיקון:
HHHHHHHH — «אני לא חייבת את זה עכשיו **ולא בכלל**» (גם «…ולא בעתיד הקרוב ולא בכלל») ⇒ UNKNOWN, אף ש-«אני לא חייבת
את זה בכלל» ⇒ מחלוקת: «בכלל» אחרי התואר לא נספר בין מילות השלילה הגורפת (בעתיד/אחר כך/אהיה/ever).
בעלים: גבי מנוע · `app/conversation.py` → `RX[Intent.DISPUTE]` / `_HE_OWE_TIMING`.
בקרות: «אני לא חייבת את זה בכלל» / «now or anytime soon, or ever» ⇒ מחלוקת; «ולא בעתיד הקרוב, רק בחודש הבא» ⇒ לא.
"""
import pytest

from app.conversation import Intent, detect


@pytest.mark.xfail(strict=True, reason="HHHHHHHH: «ולא בכלל» אחרי התואר לא נספר כשלילה גורפת")
@pytest.mark.parametrize("text", ["אני לא חייבת את זה עכשיו ולא בכלל",
                                  "אני לא חייבת את זה עכשיו ולא בעתיד הקרוב ולא בכלל"])
def test_now_and_not_at_all_is_dispute(text):
    assert Intent.DISPUTE in detect(text)


@pytest.mark.parametrize("text", ["אני לא חייבת את זה בכלל", "I don't owe this now or anytime soon, or ever"])
def test_control_dispute(text):
    assert Intent.DISPUTE in detect(text)


def test_control_near_future_not_dispute():
    assert Intent.DISPUTE not in detect("אני לא חייבת את זה עכשיו ולא בעתיד הקרוב, רק בחודש הבא")
