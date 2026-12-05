"""מנהל 481 (מבקר 300🟡 C+D): «אחרי <חג>» נפתר מלוח החגים המובנה (policy.HOLIDAYS).

מועד מבוקש = שבוע אחרי סוף החג; רק כשהחג מתחיל בתוך 60 יום. מעבר ל-max_defer_days ⇒ אותו מסלול «בדוק ואשר»
(הכרעת ראש צוות q21-19) — ההשהיה לא עוקפת את התקרה. «לפני/עד <חג>», חגים שלא בטבלה, וחג רחוק ⇒ ללא שינוי (מעורפל).
"""
from __future__ import annotations

from dataclasses import replace
from datetime import date

import pytest

from app.conversation import Intent, State, holiday_after, normalize, respond
from evals.harness import build_ctx


def _ask(text: str, today: date, state: str = "awaiting_date", **spec):
    return respond(text, replace(build_ctx({"state": state, **spec}), today=today))


@pytest.mark.parametrize(("text", "today", "want", "label"), [
    ("אשלם אחרי פסח", date(2027, 3, 25), date(2027, 5, 5), "פסח"),          # שביעי של פסח 28.4 + 7
    ("מיד אחרי הפסח", date(2027, 4, 1), date(2027, 5, 5), "פסח"),
    ("אחרי סוכות", date(2027, 9, 20), date(2027, 10, 30), "סוכות"),          # שמיני עצרת 23.10 + 7
    ("אחרי החגים", date(2027, 9, 20), date(2027, 10, 30), "החגים"),         # תשרי כולו
    ("אחרי החג", date(2027, 10, 18), date(2027, 10, 30), "החגים"),          # חול המועד
    ("אחרי ראש השנה", date(2027, 9, 20), date(2027, 10, 10), "ראש השנה"),
    ("אחרי שבועות", date(2027, 5, 20), date(2027, 6, 18), "שבועות"),
    ("after the holidays", date(2027, 9, 20), date(2027, 10, 30), "החגים"),
    ("I'll pay right after Passover", date(2027, 3, 25), date(2027, 5, 5), "פסח"),
    ("after Sukkot", date(2027, 9, 20), date(2027, 10, 30), "סוכות"),
])
def test_resolves(text, today, want, label):
    assert holiday_after(normalize(text), today) == (want, label)


@pytest.mark.parametrize(("text", "today"), [
    ("אחרי החגים", date(2026, 11, 8)),     # תשרי הבא רחוק, פסח 5 חודשים ⇒ מעורפל (mgr253 נשמר)
    ("אחרי פסח", date(2026, 12, 1)),       # מעבר ל-60 יום
    ("לפני פסח", date(2027, 3, 25)),       # «לפני» לא נפתר
    ("עד פסח", date(2027, 3, 25)),
    ("אחרי חנוכה", date(2026, 11, 20)),    # לא בטבלה
    ("אחרי המשכורת", date(2027, 3, 25)),
    ("אחרי פסח", date(2029, 8, 1)),        # הטבלה נגמרת ⇒ אין המצאה
])
def test_not_resolved(text, today):
    assert holiday_after(normalize(text), today) is None


def test_reply_names_holiday_and_goes_to_owner_over_limit():
    r = _ask("אשלם אחרי פסח", date(2027, 3, 25))
    assert r.intent == Intent.PROMISE and r.next_state == State.PROMISED
    assert r.requested_date == date(2027, 5, 5)          # 41 ימים > 14 ⇒ בעל העסק מאשר
    assert r.promise_date == date(2027, 4, 8) and r.pause_until == date(2027, 4, 9)
    assert "אחרי פסח (עד" in r.reply and "בעל העסק יאשר" in r.reply
    assert "promise_over_limit" in r.tags
    assert "עד איזה תאריך" not in r.reply


def test_within_limit_records_promise():
    r = _ask("אשלם אחרי החג", date(2027, 10, 18))
    assert r.promise_date == date(2027, 10, 30) and r.pause_until == date(2027, 10, 31)
    assert "אחרי החגים (עד" in r.reply and "ולא נשלח תזכורות עד אז" in r.reply


def test_repeat_answer_not_asked_again():
    r = _ask("אמרתי כבר, אחרי פסח", date(2027, 3, 25), bot_turns=2)
    assert r.next_state == State.PROMISED and "עד איזה תאריך" not in r.reply


def test_english_out_of_horizon_is_vague_promise_not_unknown():
    r = _ask("after the holidays", date(2026, 11, 8))
    assert r.intent == Intent.PROMISE and r.next_state == State.AWAITING_DATE and r.promise_date is None


def test_explicit_date_wins():
    r = _ask("אשלם ב-10 באפריל", date(2027, 3, 25))
    assert r.promise_date == date(2027, 4, 8) and r.requested_date == date(2027, 4, 10)
    assert "אחרי" not in r.reply


def test_promised_state_update_to_after_holiday():
    """אחרי הבטחה, «בעצם אחרי החג» = עדכון המועד (לא «לא ברור»)."""
    r = _ask("בעצם רק אחרי החג", date(2027, 10, 18), state="promised")
    assert r.intent == Intent.PROMISE and r.promise_date == date(2027, 10, 30)


# מבקר 300ℹ️ (המשך 299🟡A): «ב-29.2» מספרי מתיישר עם «29 בפברואר»
@pytest.mark.parametrize(("text", "today", "want"), [
    ("אשלם ב-29.2", date(2027, 2, 10), date(2027, 2, 28)),
    ("עד ה-29/2", date(2027, 2, 10), date(2027, 2, 28)),
    ("אשלם ב-29.2", date(2027, 3, 1), date(2028, 2, 29)),    # עבר ⇒ השנה הבאה, מעוברת
    ("אשלם ב-29.2", date(2028, 2, 10), date(2028, 2, 29)),   # שנה מעוברת ⇒ ללא שינוי
    ("אשלם ב-29.2", date(2028, 3, 1), date(2029, 2, 28)),
])
def test_numeric_feb29(text, today, want):
    from app.conversation import extract_date
    assert extract_date(normalize(text), today) == (want, False)


@pytest.mark.parametrize("text", ["אשלם ב-29.2.2027", "אשלם ב-30.2", "אשלם ב-31.11"])
def test_numeric_invalid_stays_invalid(text):
    from app.conversation import extract_date
    assert extract_date(normalize(text), date(2027, 2, 10))[0] is None
