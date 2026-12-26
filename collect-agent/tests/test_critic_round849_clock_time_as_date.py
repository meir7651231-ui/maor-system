"""מבקר 849 · MMMMMMMMMMMMMMMMMMMMMMM 🟠: שעה ביום («בשמונה בערב», «עד 12 בלילה») נקראת כתאריך.

«אשלם בשמונה בערב» / «אשלם בשש בערב» / «אשלם ב-8 בערב» ⇒ «התחייב/ה לשלם עד 8.12 (30 ימים) — מעל 14 הימים» +
promise_over_limit, השהיה עד 22.11 ושאלה לבעלים לאשר את 8.12 — הבטחה להיום (8.11) הופכת לחודש דחייה. «אשלם עד 12
בלילה» / «אשלם ב-12 בצהריים» ⇒ 12.11; «אשלם בעשר בבוקר» / «אשלם עד 10 בלילה» ⇒ 10.11. מנגד «I'll pay at 8 tonight» ⇒
8.11 (תקין); «אשלם הערב» ⇒ 8.11 (תקין); «אשלם מחר בבוקר» ⇒ 9.11 (תקין). וגם «אשלם עד חצות» / «עד הצהריים» / «עד
18:00» ⇒ בלי תאריך.
בקרות: «אשלם הערב» ⇒ 8.11; «I'll pay at 8 tonight» ⇒ 8.11.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

CASES = ["אשלם בשמונה בערב", "אשלם ב-8 בערב", "אשלם עד 12 בלילה", "אשלם בעשר בבוקר"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="MMMMMMMMMMMMMMMMMMMMMMM: «אשלם בשמונה בערב» ⇒ 8.12")
@pytest.mark.parametrize("text", CASES)
def test_clock_time_is_today(text):
    d = _d(text)
    assert str(d.promise_date) == "2026-11-08", (d.promise_date, d.tags)


@pytest.mark.parametrize("text", ["אשלם הערב", "I'll pay at 8 tonight"])
def test_control(text):
    assert str(_d(text).promise_date) == "2026-11-08"
