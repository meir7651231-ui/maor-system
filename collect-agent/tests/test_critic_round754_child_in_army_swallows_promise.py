"""מבקר 754 · UUUUUUUUUUUUUUUUUUU 🟠: רגרסיה מ-74f7fab4 (סגירת 750) — «הבן שלי בצבא, אשלם מחר» ⇒ reservist, ההבטחה אבדה.

לפני 74f7fab4: «הבן שלי בצבא, אשלם מחר» ⇒ PROMISE עד 9.11 (השהיה ל-10.11). אחרי: CANT_PAY + `reservist` + השהיה עד 8.12,
promise_date=None — הלקוח/ה אמר/ה שישלם/תשלם מחר, וקיבל/ה חודש בלי תזכורת ובעל העסק רואה «מילואים» במקום הבטחה.
ילד/ה בשירות סדיר אינו מצב שהלקוח/ה עצמו/ה מוגן/ת בו (בניגוד ל«אני במילואים» / «בעלי במילואים»), והתיקון של 750 נועד
לשירות **של הלקוח/ה**. אי-עקביות: «my son is in the army, I'll pay tomorrow» ⇒ PROMISE 9.11 (תקין);
«החבר שלי בצבא ואני אשלם מחר» ⇒ PROMISE 9.11.
בקרות: «אני במילואים» ⇒ reservist; האנגלית והחבר ⇒ 9.11.
"""
from datetime import date

import pytest

from app.conversation import respond
from evals.harness import build_ctx

CHILD_IN_ARMY = [("הבן שלי בצבא, אשלם מחר", date(2026, 11, 9)), ("הבת שלי בצבא, אשלם מחר", date(2026, 11, 9)),
                 ("הבן שלי בצבא, אשלם ביום חמישי", date(2026, 11, 12))]
CONTROLS = [("my son is in the army, I'll pay tomorrow", date(2026, 11, 9)),
            ("החבר שלי בצבא ואני אשלם מחר", date(2026, 11, 9))]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="UUUUUUUUUUUUUUUUUUU: «הבן שלי בצבא, אשלם מחר» ⇒ reservist עד 8.12, ההבטחה אבדה")
@pytest.mark.parametrize("text,expected", CHILD_IN_ARMY)
def test_child_in_army_keeps_promise(text, expected):
    d = _d(text)
    assert d.promise_date == expected, (d.intent, d.tags, d.pause_until)


@pytest.mark.parametrize("text,expected", CONTROLS)
def test_control_en_and_friend_keep_promise(text, expected):
    assert _d(text).promise_date == expected


def test_control_self_reservist():
    d = _d("אני במילואים")
    assert "reservist" in d.tags and d.pause_until == date(2026, 12, 8)
