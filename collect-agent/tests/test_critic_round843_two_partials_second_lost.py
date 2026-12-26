"""מבקר 843 · GGGGGGGGGGGGGGGGGGGGGGG 🟠: שני תשלומים חלקיים שאינם מכסים את היתרה ⇒ התשלום השני (13.11) אובד.

1027 תיקן פיצול שמכסה את הכול («רבע מחר ושלושה רבעים ביום שישי» ⇒ 300 + 13.11). אבל כשסכום שני החלקים קטן מהיתרה:
«אשלם 300 מחר ו-300 ביום שישי» / «I'll pay 300 tomorrow and 300 on Friday» ⇒ partial 300 «היתרה 900 ₪ נשארת פתוחה» —
ה-300 של יום שישי נעלם; «אשלם רבע מחר ורבע ביום שישי» / «אשלם שליש מחר ושליש ביום שישי» / «אשלם 25% מחר ו-25% ביום
שישי» ⇒ PROMISE בלי תגיות כאילו הכול מחר. וגם «אשלם 800 מחר ו-800 ביום שישי» (1,600 > 1,200) ⇒ «היתרה 400 פתוחה», בלי
אזהרה.
בקרות: «אשלם 300 מחר והשאר ביום שישי» / «אשלם רבע מחר ושלושה רבעים ביום שישי» ⇒ 13.11.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

CASES = ["אשלם 300 מחר ו-300 ביום שישי", "I'll pay 300 tomorrow and 300 on Friday",
         "אשלם רבע מחר ורבע ביום שישי", "אשלם 25% מחר ו-25% ביום שישי"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="GGGGGGGGGGGGGGGGGGGGGGG: «300 מחר ו-300 ביום שישי» ⇒ 13.11 אובד")
@pytest.mark.parametrize("text", CASES)
def test_second_partial_kept(text):
    d = _d(text)
    assert "partial_promise" in d.tags and "13.11" in d.owner_summary, (d.intent, d.tags)


@pytest.mark.parametrize("text", ["אשלם 300 מחר והשאר ביום שישי", "אשלם רבע מחר ושלושה רבעים ביום שישי"])
def test_control(text):
    assert "13.11" in _d(text).owner_summary
