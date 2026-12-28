"""מנהל 1046 · מבקר 857: «אשלם 48 שעות ממחר» ⇒ היה בלי תאריך; «48 שעות מיום שישי» ⇒ יום שישי עצמו; «48 hours from
tomorrow» ⇒ מחר. עכשיו: N שעות (24 ומעלה) + עוגן-יום ⇒ עוגן + N // 24 ימים, כמו «N ימים מ<עוגן>» (811)."""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text,day", [
    ("אשלם 24 שעות ממחר", "2026-11-10"),
    ("אשלם 48 שעות ממחר", "2026-11-11"),
    ("אשלם 72 שעות ממחר", "2026-11-12"),
    ("אשלם 48 שעות אחרי יום שישי", "2026-11-15"),
    ("אשלם 48 שעות מה-15", "2026-11-17"),
    ("I'll pay 48 hours after Friday", "2026-11-15"),
    ("I'll pay 72 hrs from the 15th", "2026-11-18"),
])
def test_hours_from_anchor_day(text, day):
    d = _d(text)
    assert d.intent is Intent.PROMISE and str(d.promise_date) == day, (d.intent, d.promise_date)
    assert "partial_promise" not in d.tags      # המספר הוא משך, לא סכום (1041)


@pytest.mark.parametrize("text,day", [
    ("אשלם 48 שעות ממחר", "2026-11-11"), ("אשלם יומיים ממחר", "2026-11-11"),     # שעות = אותו יום כמו ימים
    ("אשלם 48 שעות מהיום", "2026-11-10"),                                        # 1042 לא משתנה
    ("אשלם מחר", "2026-11-09"),
])
def test_same_as_days_and_unchanged(text, day):
    assert str(_d(text).promise_date) == day


@pytest.mark.parametrize("text", ["אשלם 48 שעות מהמשכורת"])
def test_not_touched(text):
    assert _d(text).promise_date is None      # עוגן שאינו יום — שארית


def test_under_24_hours_from_tomorrow_is_tomorrow():
    # מנהל 1048 (מבקר 858): «ממחר» הוא עוגן ⇒ פחות מיממה ממחר = מחר (שארית 1046 א נסגרה לעוגן «מחר»)
    d = _d("אשלם 8 שעות ממחר")
    assert str(d.promise_date) == "2026-11-09" and "partial_promise" not in d.tags


def test_amount_after_hours_from_tomorrow_is_partial():
    d = _d("אשלם 48 שעות ממחר 300")
    assert "partial_promise" in d.tags and d.promised_agorot == 30000 and str(d.promise_date) == "2026-11-11"
