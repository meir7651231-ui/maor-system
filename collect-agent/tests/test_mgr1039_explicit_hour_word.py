"""מנהל 1039 (מבקר 851 🟡): «השעה X» / «בשעה X» / «X o'clock» בלי בוקר / ערב ⇒ שעה היום, לא «בלי מועד».

לא משתנה: בלי המילה «שעה» («אשלם ב-8», «אשלם בשמונה») · «מחר בשעה 8» ⇒ מחר · «בשעה 8 לחודש» · שאלה.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", [
    "אשלם עד השעה 8", "אשלם עד השעה 18", "אשלם בשעה 10", "אשלם בשעה שמונה", "אשלם עד שעה 23",
    "אשלם בשעה 8 וחצי", "אשלם בשעה שתים עשרה", "I'll pay at 8 o'clock", "I'll pay by 10 o’clock",
    "I will pay before 5 oclock",
])
def test_explicit_hour_is_today(text):
    d = _d(text)
    assert str(d.promise_date) == "2026-11-08", (d.promise_date, d.tags)
    assert "clock_time_today" in d.tags
    assert "נקרא כשעה ביום" in (d.owner_summary or "")


@pytest.mark.parametrize("text", ["אשלם מחר בשעה 8", "אשלם מחר עד השעה 10", "I'll pay tomorrow at 8 o'clock"])
def test_other_day_wins(text):
    assert str(_d(text).promise_date) == "2026-11-09"


@pytest.mark.parametrize("text", ["אשלם ב-8", "אשלם בשמונה", "אשלם ב-8 לחודש", "אשלם בשעה 8?", "אשלם בשעה 30"])
def test_unchanged(text):
    d = _d(text)
    assert "clock_time_today" not in d.tags
    assert str(d.promise_date) != "2026-11-08"
