"""מבקר 832 · VVVVVVVVVVVVVVVVVVVVVV 🟠: «אשלם חצי מחר» / «I'll pay half tomorrow» ⇒ PROMISE בלי partial (כאילו הכול).

«אשלם חצי מחר» / «אשלם חצי מהסכום מחר» / «אעביר חצי ביום שישי» / «I'll pay half tomorrow» / «I'll pay half of it on
Friday» / «אשלם רבע מחר» ⇒ PROMISE בלי partial_promise — לבעלים «התחייב/ה לשלם עד 9.11», כאילו יגיע כל ה-1,200 ₪.
המקבילה בתשלום שבוצע תקינה: «שילמתי חצי» ⇒ PAID_CLAIM partial. (חצי = 600 ₪ מתוך 1,200 — לא סכום עמום.)
בקרות: «שילמתי חצי» ⇒ partial; «אשלם 600 מחר» ⇒ partial_promise.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

CASES = ["אשלם חצי מחר", "אשלם חצי מהסכום מחר", "I'll pay half tomorrow", "אעביר חצי ביום שישי",
         "I'll pay half of it on Friday", "אשלם את החצי מחר"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


# נסגר במנהל 1017 (`_promised_half_1017`) — ה-xfail הוסר
@pytest.mark.parametrize("text", CASES)
def test_half_promise_is_partial(text):
    d = _d(text)
    assert "partial_promise" in d.tags, (d.intent, d.tags)


def test_control_paid_half():
    assert "partial" in _d("שילמתי חצי").tags


def test_control_600():
    assert "partial_promise" in _d("אשלם 600 מחר").tags
