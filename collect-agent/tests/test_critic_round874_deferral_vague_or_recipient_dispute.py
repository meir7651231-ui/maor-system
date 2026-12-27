"""מבקר 874 · lllllllllllllllllllllll 🔴: «לא אשלם עכשיו, אשלם אחרי X» (מועד-עמום) / «לא אשלם לך היום, ...» ⇒ DISPUTE.

תיקון 873 (3f58ee42): «לא אשלם עכשיו, אשלם בשבוע הבא / ב-20 לחודש / בסוף החודש» ⇒ PROMISE (תקין). אבל כשהמועד עמום
(«אחרי המשכורת» / «אחרי החגים» / «כשאחזור לארץ» — לבד ⇒ PROMISE vague_date), או כשהשלילה נושאת מושא-נמען («לא אשלם לך
היום, אשלם מחר» / «לא אשלם לכם עכשיו, אשלם בשבוע הבא») ⇒ DISPUTE 🔴 «חולק/ת על החוב» — דחייה מסומנת כהתכחשות.
בקרות: «לא אשלם עכשיו, אשלם בשבוע הבא» ⇒ PROMISE; «לא אשלם עכשיו כי החשבון שגוי» ⇒ DISPUTE.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

CASES = ["לא אשלם עכשיו, אשלם אחרי המשכורת", "לא אשלם עכשיו, אשלם אחרי החגים",
         "לא אשלם לך היום, אשלם מחר", "לא אשלם לכם עכשיו, אשלם בשבוע הבא"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="lllllllllllllllllllllll: «לא אשלם עכשיו, אשלם אחרי המשכורת» ⇒ DISPUTE")
@pytest.mark.parametrize("text", CASES)
def test_deferral_not_dispute(text):
    d = _d(text)
    assert d.intent == Intent.PROMISE, (d.intent, d.tags)


def test_control_promise():
    assert _d("לא אשלם עכשיו, אשלם בשבוע הבא").intent == Intent.PROMISE


def test_control_dispute():
    assert _d("לא אשלם עכשיו כי החשבון שגוי").intent == Intent.DISPUTE
