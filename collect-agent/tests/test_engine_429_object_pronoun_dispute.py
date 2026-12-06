"""מבקר 429 · NNNNNNN 🟠 [מנוע AI]: «אני לא חייבת אותה» (כינוי מושא = החשבונית) ו«1003 לא נכונה» (מספר מסמך בלי
המילה «חשבונית») לא זוהו כמחלוקת ⇒ בהודעה עם הבטחה על חשבונית אחרת המחלוקת נבלעה ונבנתה תזכורת לחשבונית שבמחלוקת.
כלל-הלולאה: צמצום/הרחבה של כוונה מגינה ⇒ גם בקרות שליליות (פנייה לעסק, שם-פועל, טלפון) נשארות מחוץ למחלוקת."""
from __future__ import annotations

import pytest

from app.conversation import detect


def _iv(t):
    return [i.value for i in detect(t)]


@pytest.mark.parametrize("text", [
    "אני לא חייבת אותה", "אני לא חייב אותו", "אנחנו לא חייבים אותם כסף", "לא חייבת אותה, אשלם מחר",
    "1003 לא נכונה", "1003 בכלל לא נכונה", "החשבונית 1003 שגויה", "1003 שגויה",
])
def test_dispute_detected(text):
    assert "dispute" in _iv(text)


def test_combined_message_keeps_both():
    iv = _iv("1003 לא נכונה, אני לא חייבת אותה. 1001 אשלם מחר")
    assert "dispute" in iv and "promise" in iv


@pytest.mark.parametrize("text", [
    "אתם לא חייבים אותה עכשיו",        # פנייה לעסק — לא הצהרה של הלקוחה
    "אני לא חייב אותו לשלם",            # שם-פועל אחריו
    "המספר 0501234567 לא נכון",         # טלפון, לא מספר מסמך
    "1001 לא נכון שלא שילמתי",          # «לא נכון ש…» = הכחשה של טענה, לא מחלוקת על המסמך
])
def test_no_false_dispute(text):
    assert "dispute" not in _iv(text)
