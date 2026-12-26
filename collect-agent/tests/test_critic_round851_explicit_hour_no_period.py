"""מבקר 851 · OOOOOOOOOOOOOOOOOOOOOOO 🟡: שארית f08da7d1 (1037) — «השעה X» בלי בוקר / ערב ⇒ בלי תאריך.

1037 תיקן שעת שעון: «אשלם בשמונה בערב» / «בשעה 8 בערב» / «עד 20:00» ⇒ 8.11 + clock_time_today (תקין). אבל
כשהמילה «השעה» מפורשת ואין בוקר / ערב / נקודתיים: «אשלם עד השעה 8» / «אשלם עד השעה 18» / «אשלם בשעה 10» / «אשלם בשעה
שמונה» / «I'll pay at 8 o'clock» ⇒ PROMISE בלי תאריך — «שאלתי עד מתי», השהיה ל-3 ימים, אף שהלקוח אמר בבירור היום.
מנגד «אשלם מחר בשעה 8» ⇒ 9.11 (תקין).
בקרות: «אשלם בשעה 8 בערב» / «אשלם עד 20:00» ⇒ 8.11.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

CASES = ["אשלם עד השעה 8", "אשלם עד השעה 18", "אשלם בשעה 10", "I'll pay at 8 o'clock"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="OOOOOOOOOOOOOOOOOOOOOOO: «אשלם עד השעה 8» בלי תאריך")
@pytest.mark.parametrize("text", CASES)
def test_explicit_hour_is_today(text):
    d = _d(text)
    assert str(d.promise_date) == "2026-11-08", (d.promise_date, d.tags)


@pytest.mark.parametrize("text", ["אשלם בשעה 8 בערב", "אשלם עד 20:00"])
def test_control(text):
    assert str(_d(text).promise_date) == "2026-11-08"
