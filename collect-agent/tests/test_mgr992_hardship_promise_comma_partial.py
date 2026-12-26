"""מנהל 992 (מבקר 810 🟠): קושי + הבטחה עם מועד נרשמת גם בלי «אבל» (מפריד משפטים יחיד) וגם כשהיא חלקית-מדויקת.

היה: «אין לי כסף, אשלם מחר» / «I'm broke, I'll pay 200 on Friday» ⇒ CANT_PAY + הצעת פריסה, בלי מועד ובלי מעקב.
"""
import pytest

from app.conversation import HARDSHIP_THEN_PROMISE_TAG_990, Intent, Stop, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize(("text", "when"), [
    ("אין לי כסף, אשלם מחר", "2026-11-09"),
    ("אין לי כסף. אשלם מחר", "2026-11-09"),
    ("פיטרו אותי, אשלם ביום שישי", "2026-11-13"),
    ("I'm broke, I'll pay Friday", "2026-11-13"),
    ("I'm broke. I'll pay Friday.", "2026-11-13"),
])
def test_comma_form_records_promise(text, when):
    d = _d(text)
    assert d.intent is Intent.PROMISE and str(d.promise_date) == when, (d.intent, d.promise_date)
    assert d.stop is Stop.PAUSE and d.pause_until is not None and d.pause_until > d.promise_date
    assert HARDSHIP_THEN_PROMISE_TAG_990 in d.tags and not d.plan and d.promised_agorot is None
    assert "קושי" in d.owner_summary and "פריס" not in (d.reply or "")


@pytest.mark.parametrize(("text", "when", "agorot"), [
    ("אין לי כסף אבל אשלם 200 מחר", "2026-11-09", 20000),
    ("I'm broke but I'll pay 200 on Friday", "2026-11-13", 20000),
    ("I'm broke, I'll pay 200 on Friday", "2026-11-13", 20000),
    # מנהל 1017: «חצי» לבד ⇒ חצי מהיתרה (1,200 ₪) נרשם כסכום שהובטח (היה None)
    ("I lost my job but I'll pay half on Friday", "2026-11-13", 60000),
    ("אין לי כסף, אשלם חצי מחר", "2026-11-09", 60000),
])
def test_partial_dated_promise_is_tracked(text, when, agorot):
    d = _d(text)
    assert d.intent is Intent.PROMISE and str(d.promise_date) == when, (d.intent, d.promise_date)
    assert d.promised_agorot == agorot and d.stop is Stop.PAUSE and not d.plan
    assert HARDSHIP_THEN_PROMISE_TAG_990 in d.tags
    assert "לחלק מהסכום" in d.owner_summary and "היתרה" in d.owner_summary   # הבעלים יודע שההתחייבות חלקית


@pytest.mark.parametrize("text", [
    "I'll pay Friday, I'm broke",                      # סדר הפוך — הקושי הוא העיקר
    "אשלם מחר, אין לי כסף",
    "I'm broke, I'll pay when I can",                  # בלי התחייבות
    "אין לי כסף, אולי אשלם מחר",
    "אין לי כסף אבל אשלם חלק מחר",                      # חלקי בלי סכום
    "I'm broke but I'll pay some on Friday",
    "אין לי כסף, אשלם מחר, סליחה",                      # יותר ממפריד אחד — לא מנחשים
    "אין לי כסף, אשלם מחר?",                            # שאלה
    "I'm broke, I'll pay next year",                   # מועד רחוק
    "אין לי כסף החודש, אשלם ביום שישי",                  # חלון זמן בקושי בלי «אבל» — סותר את המועד (887)
    "I'm broke this week, I'll pay Friday",
    "I'm broke and I'll pay Friday",                   # בלי מפריד
    "אין לי כסף, אשלם חצי מחר ואת השאר בחודש הבא",       # פריסה בפועל
])
def test_unchanged_stays_hardship(text):
    d = _d(text)
    assert d.intent is Intent.CANT_PAY and d.promise_date is None, (d.intent, d.promise_date)
    assert HARDSHIP_THEN_PROMISE_TAG_990 not in d.tags


@pytest.mark.parametrize(("text", "intent"), [
    ("אין לי כסף, לא אשלם מחר", Intent.CANT_PAY),   # מנהל 994 (מבקר 812): קושי, לא מחלוקת
    ("I'm broke, I won't pay Friday", Intent.CANT_PAY),   # מנהל 994 (מבקר 812)
    ("I'm broke, stop texting me. I'll pay Friday", Intent.OPT_OUT),
    ("אין לי כסף, שילמתי אתמול", Intent.PAID_CLAIM),
    ("she has dementia, I'll pay Friday", Intent.CANT_PAY),   # רגיש — לא נוגעים (שארית 991 ב)
])
def test_other_intents_untouched(text, intent):
    d = _d(text)
    assert d.intent is intent and HARDSHIP_THEN_PROMISE_TAG_990 not in d.tags
