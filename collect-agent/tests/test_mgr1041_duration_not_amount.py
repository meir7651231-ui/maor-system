"""מנהל 1041 · מבקר 853 נסגר: מספר שצמוד ליחידת זמן («48 שעות אחרי», «10 ימים אחרי») הוא משך, לא סכום.

היה: partial_promise על «48 ₪ / 10 ₪» שלא נאמרו. עכשיו: הבטחה בלי סכום. סכום אמיתי לצד משך נשאר,
ו«500 יום ראשון» (סכום + יום בשבוע) אינו משך.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", [
    "אשלם 24 שעות אחרי שאקבל משכורת", "אשלם 30 יום אחרי", "אשלם 14 יום אחרי החג", "אשלם 2 שבועות אחרי המשכורת",
    "I'll pay 10 days after payday", "אשלם 48 שעות אחרי יום שישי",
])
def test_duration_is_not_amount(text):
    d = _d(text)
    assert "partial_promise" not in d.tags and d.promised_agorot is None, d.owner_summary[:80]


@pytest.mark.parametrize(("text", "want"), [
    ("אשלם 500 תוך 48 שעות", 50000), ("אשלם 500 בעוד 10 ימים", 50000), ("I'll pay 300 in 10 days", 30000),
    ("אשלם 200 כל 30 יום", 20000), ("אשלם 500 יום ראשון", 50000), ("אשלם 100 ביום שישי", 10000),
])
def test_real_amount_next_to_duration_stays(text, want):
    d = _d(text)
    assert "partial_promise" in d.tags and d.promised_agorot == want, d.owner_summary[:80]
