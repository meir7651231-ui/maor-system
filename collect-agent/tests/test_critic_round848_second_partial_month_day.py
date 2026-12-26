"""מבקר 848 · LLLLLLLLLLLLLLLLLLLLLLL 🟠: שארית 6d676d92 (1033) — חלק שני ביום-בחודש / תאריך מפורש ⇒ אובד.

1033 תיקן מועדים צמודים («100 מחר ו-100 מחרתיים» ⇒ «ועוד 100 עד 10.11»), ו-«300 מחר ו-300 בראשון לחודש» ⇒ «ועוד 300
עד 1.12» (תקין). אבל «אשלם 300 מחר ו-300 ב-20 לחודש» / «אשלם 300 מחר ו-300 ב-20.11» / «I'll pay 300 tomorrow and 300 on
the 20th» / «אשלם 300 היום ו-300 ב-15 לחודש» ⇒ partial 300 «היתרה 900 ₪ נשארת פתוחה» — ה-300 של ה-20 / ה-15 נעלם. וגם
שלושה חלקים: «אשלם 300 מחר, 300 ביום שישי ו-300 בשבוע הבא» / «100 היום, 100 מחר ו-100 מחרתיים» ⇒ רק הראשון נשמר.
בקרות: «אשלם 300 מחר ו-300 בראשון לחודש» / «אשלם 100 מחר ו-100 מחרתיים» ⇒ second_partial_promised.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

CASES = [("אשלם 300 מחר ו-300 ב-20 לחודש", "20.11"), ("אשלם 300 מחר ו-300 ב-20.11", "20.11"),
         ("I'll pay 300 tomorrow and 300 on the 20th", "20.11"), ("אשלם 300 היום ו-300 ב-15 לחודש", "15.11")]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="LLLLLLLLLLLLLLLLLLLLLLL: «300 מחר ו-300 ב-20 לחודש» ⇒ ה-20 אובד")
@pytest.mark.parametrize(("text", "day"), CASES)
def test_second_partial_on_month_day(text, day):
    d = _d(text)
    assert "second_partial_promised" in d.tags and day in d.owner_summary, (d.tags,)


@pytest.mark.parametrize("text", ["אשלם 300 מחר ו-300 בראשון לחודש", "אשלם 100 מחר ו-100 מחרתיים"])
def test_control(text):
    assert "second_partial_promised" in _d(text).tags
