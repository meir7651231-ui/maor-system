"""מבקר 835 · YYYYYYYYYYYYYYYYYYYYYY 🟠 רגרסיה c115c562 (מנהל 1019): משך + «אחרי <אירוע לא ידוע>» ⇒ תאריך מומצא.

1019 קרא «אשלם בשבוע / ביומיים / בשלושה ימים» כמועד (תקין). אבל כשהמשך נמדד מאירוע שתאריכו לא ידוע: «אשלם בשבוע אחרי
החג» / «אשלם בשבוע אחרי המשכורת» ⇒ 15.11; «אשלם ביומיים אחרי המשכורת» ⇒ 10.11; «אשלם בשלושה ימים אחרי שאקבל משכורת» ⇒
11.11 — המשך נספר מהיום, והבעלים רואה «התחייב/ה עד 15.11» כמו התחייבות ודאית. לפני 1019 (c115c562^): vague_date (שואל
«עד מתי») — תקין. «אשלם בשבוע שאחרי חנוכה» / «אשלם אחרי החג» ⇒ vague_date גם אחרי 1019 (תקין).
בקרות: «אשלם בשבוע» ⇒ 15.11; «אשלם אחרי החג» ⇒ vague_date.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

CASES = ["אשלם בשבוע אחרי החג", "אשלם בשבוע אחרי המשכורת", "אשלם ביומיים אחרי המשכורת",
         "אשלם בשלושה ימים אחרי שאקבל משכורת"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="YYYYYYYYYYYYYYYYYYYYYY: «אשלם בשבוע אחרי החג» ⇒ 15.11 מומצא")
@pytest.mark.parametrize("text", CASES)
def test_duration_after_unknown_event_is_vague(text):
    d = _d(text)
    assert d.promise_date is None, (d.intent, d.promise_date, d.tags)


def test_control_plain_week():
    assert str(_d("אשלם בשבוע").promise_date) == "2026-11-15"


def test_control_after_holiday():
    assert "vague_date" in _d("אשלם אחרי החג").tags
