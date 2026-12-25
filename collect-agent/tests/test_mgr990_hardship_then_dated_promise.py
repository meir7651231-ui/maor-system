"""מנהל 990 (מבקר 808 🟠): קושי + «אבל» + התחייבות עם מועד ⇒ ההבטחה נרשמת ונעקבת (היה: CANT_PAY + הצעת פריסה, בלי מועד).

הבאג: «אין לי כסף החודש אבל אשלם מחר», «I'm broke but I'll pay Friday» ⇒ הצעת פריסה 3×400, promise_date=None — מי
שהתחייב/ה לשלם הכול ביום מסוים קיבל/ה הצעת פריסה, והמועד לא נרשם. השער צר: מילת ניגוד מפורשת + סיפא שהיא הבטחה
נקייה עם מועד. הבטחה מסויגת / חלקית / מותנית / רחוקה, שאלה, וסדר הפוך — נשארים כמו שהיו (ננעל כאן).
"""
import pytest

from app.conversation import HARDSHIP_THEN_PROMISE_TAG_990, Intent, Stop, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize(("text", "when"), [
    ("אין לי כסף החודש אבל אשלם מחר", "2026-11-09"),
    ("אין לי כסף, אך אשלם ביום שישי", "2026-11-13"),
    ("אני במינוס אבל אעביר מחר", "2026-11-09"),
    ("I'm broke but I'll pay Friday", "2026-11-13"),
    ("I'm broke, however I'll pay on Friday", "2026-11-13"),
    ("after rent I have nothing left, but I'll pay you Friday", "2026-11-13"),
    ("I lost my job but I'll pay Friday", "2026-11-13"),
])
def test_hardship_then_dated_promise_is_recorded(text, when):
    d = _d(text)
    assert d.intent is Intent.PROMISE and str(d.promise_date) == when, (d.intent, d.promise_date)
    assert d.stop is Stop.PAUSE and d.pause_until is not None and d.pause_until > d.promise_date
    assert HARDSHIP_THEN_PROMISE_TAG_990 in d.tags and not d.plan
    assert "קושי" in d.owner_summary and text[:40] in d.owner_summary   # הבעלים רואה את ההודעה המלאה ואת הקושי
    assert "פריס" not in (d.reply or "")   # ללקוח/ה לא נשלחת הצעת פריסה


@pytest.mark.parametrize("text", [
    "אין לי כסף החודש",                              # קושי לבדו
    "I'm broke",
    "אין לי כסף אבל אשלם חלק מחר",                    # חלקי
    "I'm broke but I'll pay some on Friday",       # סכום מפורש + מועד עבר ל-test_mgr992 (מבקר 810)
    "I'm broke but I'll try to pay Friday",          # מסויג
    "אין לי כסף אבל אולי אשלם מחר",
    "I'm broke but I'll pay Friday if I get paid",   # מותנה
    "אין לי כסף החודש אבל אשלם מחר?",                # שאלה
    "I'm broke but I'll pay next year",              # מועד רחוק
    "I'll pay Friday but I'm broke",                 # סדר הפוך — הקושי הוא העיקר
])
def test_unchanged_stays_hardship(text):
    d = _d(text)
    assert d.intent is Intent.CANT_PAY and d.promise_date is None, (d.intent, d.promise_date)
    assert HARDSHIP_THEN_PROMISE_TAG_990 not in d.tags


def test_refusal_after_hardship_is_not_a_promise():
    d = _d("I'm broke but I won't pay Friday")
    assert d.intent is not Intent.PROMISE and d.promise_date is None


def test_plain_promise_has_no_hardship_tag():
    d = _d("אשלם מחר")
    assert d.intent is Intent.PROMISE and HARDSHIP_THEN_PROMISE_TAG_990 not in d.tags
