"""מבקר 808 · WWWWWWWWWWWWWWWWWWWWW 🟠: קושי + הבטחה עם מועד ⇒ CANT_PAY + הצעת-פריסה; ההבטחה עצמה אבדה.

«אין לי כסף החודש אבל אשלם מחר» / «I'm broke but I'll pay Friday» / «after rent I have nothing left, but I'll pay you
Friday» (האחרונה = רגרסיה מ-749f2da1, לפני: PROMISE 13.11) ⇒ CANT_PAY, promise_date=None, pause_until=None;
לבעלים «סיפר/ה על
קושי. טיוטת הצעה: 3 תשלומים של 400 ₪», ולחייב/ת נשלחת הצעת פריסה — אף שהוא/היא התחייב/ה לשלם את כל הסכום ביום מסוים.
אין מעקב אחרי ההבטחה (לא מתוזמנת בדיקה ב-9.11 / 13.11). בקרות: «אין לי כסף החודש» ⇒ CANT_PAY; «אשלם מחר» ⇒ PROMISE 9.11.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

CASES = [("אין לי כסף החודש אבל אשלם מחר", "2026-11-09"), ("I'm broke but I'll pay Friday", "2026-11-13"),
         ("after rent I have nothing left, but I'll pay you Friday", "2026-11-13")]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="WWWWWWWWWWWWWWWWWWWWW: «אין לי כסף החודש אבל אשלם מחר» ⇒ ההבטחה אבדה")
@pytest.mark.parametrize(("text", "when"), CASES)
def test_hardship_then_dated_promise_keeps_date(text, when):
    d = _d(text)
    assert str(d.promise_date) == when, (d.intent, d.promise_date, d.pause_until)


def test_control_hardship_only():
    assert _d("אין לי כסף החודש").intent is Intent.CANT_PAY


def test_control_plain_promise():
    d = _d("אשלם מחר")
    assert d.intent is Intent.PROMISE and str(d.promise_date) == "2026-11-09"
