"""מנהל 970 · מבקר 789 (🔴) + שארית 969 (ב) (🟠): סירוב / הכחשה שנקראו כהבטחה.

«אין סיכוי שאשלם מחר», «אין מצב שאשלם ביום שישי», «there's no chance I'll pay tomorrow» ⇒ נרשמו כהבטחה עם מועד
והתזכורות הושהו; «מי אמר שאשלם מחר?», «מתי אמרתי שאשלם מחר?» ⇒ אותו דבר. עכשיו: סירוב ⇒ מחלוקת (כמו «לא אשלם»),
הכחשה ⇒ «הודעה שלא זיהיתי» (כמו «לא אמרתי שאשלם מחר»); המשך מזוהה אחרי הפסוקית שנשללה הוא התשובה.
"""
from datetime import date

import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


REFUSALS = [
    "אין סיכוי שאשלם מחר", "אין מצב שאשלם ביום שישי", "אין סיכוי שאשלם", "אין סיכוי שאשלם השבוע",
    "אין סיכוי שאני אשלם מחר", "אין סיכוי שנשלם מחר", "אין סיכוי בעולם שאשלם מחר", "אין שום סיכוי שאשלם מחר",
    "אין סיכוי שאעביר מחר", "אין מצב שאשלם את כל הסכום מחר", "אין סיכוי שאשלם ב-15.11",
    "אין סיכוי שאשלם מחר, תשכחו מזה", "היי, אין מצב שאשלם מחר",
    "there's no chance I'll pay tomorrow", "there is no way I'll pay tomorrow", "no way I'll pay tomorrow",
    "no chance I'm paying tomorrow", "no way am I paying tomorrow", "there's no way I'm paying tomorrow",
    "not a chance I'll pay tomorrow",
]


@pytest.mark.parametrize("text", REFUSALS)
def test_refusal_is_dispute_without_pause_date(text):
    d = _d(text)
    assert d.intent is Intent.DISPUTE, (d.intent, d.promise_date)
    assert d.promise_date is None and d.pause_until is None
    assert text[:40] in (d.owner_summary or "")   # הציטוט לבעל העסק — במילים של הלקוח


DENIALS = [
    "מי אמר שאשלם מחר?", "מי אמר שאשלם מחר", "מתי אמרתי שאשלם מחר?", "מי סיכם שאשלם מחר?",
    "ממתי סיכמנו שאשלם מחר?", "אף אחד לא אמר שאשלם מחר", "מי אמר שאעביר מחר?", "מי אמר שאני משלם מחר?",
    "מי אמר שאשלם?", "מי אמר לך שאשלם מחר", "מאיפה הבאת שאשלם מחר", "האם סיכמנו שאשלם מחר?",
    "איפה כתוב שאשלם מחר",
]


@pytest.mark.parametrize("text", DENIALS)
def test_denial_is_unknown_and_reminders_not_paused(text):
    d = _d(text)
    assert d.intent is Intent.UNKNOWN, (d.intent, d.promise_date)
    assert d.promise_date is None and d.pause_until is None
    assert text in (d.owner_summary or "")


@pytest.mark.parametrize("text,when", [
    ("אין סיכוי שאשלם מחר, אשלם ביום שישי", date(2026, 11, 13)),
    ("אין סיכוי שאשלם היום, אשלם מחר", date(2026, 11, 9)),
    ("מי אמר שאשלם מחר? אשלם ביום שישי", date(2026, 11, 13)),
    ("there's no chance I'll pay tomorrow, I'll pay on Friday", date(2026, 11, 13)),
])
def test_real_promise_after_refused_clause_wins(text, when):
    d = _d(text)
    assert d.intent is Intent.PROMISE and d.promise_date == when
    assert text[:40] in (d.owner_summary or "")


@pytest.mark.parametrize("text,intent", [
    ("אין סיכוי שאשלם מחר, כבר שילמתי", Intent.PAID_CLAIM),
    ("no way I'll pay tomorrow, I already paid", Intent.PAID_CLAIM),
    ("אין סיכוי שאשלם מחר. תסירו אותי", Intent.OPT_OUT),
])
def test_recognised_continuation_wins(text, intent):
    assert _d(text).intent is intent


def test_promise_without_date_after_refused_clause():
    d = _d("אין סיכוי שאשלם מחר, אבל אשלם")
    assert d.intent is Intent.PROMISE and d.promise_date is None   # קודם: הבטחה ל-9.11 — המועד שנשלל


# ננעל שלא השתנה
@pytest.mark.parametrize("text,when", [
    ("אשלם מחר", date(2026, 11, 9)), ("סיכמנו שאשלם מחר", date(2026, 11, 9)), ("אמרתי שאשלם מחר", date(2026, 11, 9)),
    ("לא, אשלם מחר", date(2026, 11, 9)), ("אין סיכוי, אשלם מחר", date(2026, 11, 9)),
    ("אין מצב! אשלם מחר", date(2026, 11, 9)), ("סיכמנו שאשלם מחר?", date(2026, 11, 9)),
    ("אין סיכוי שאשלם לפני יום שישי", date(2026, 11, 13)), ("no way I'll pay before Friday", date(2026, 11, 13)),
    ("I'll pay tomorrow, no way I'll pay today", date(2026, 11, 9)),
    ("אם יש סיכוי שאשלם מחר אעדכן", date(2026, 11, 9)),
])
def test_unchanged_promises(text, when):
    d = _d(text)
    assert d.intent is Intent.PROMISE and d.promise_date == when


@pytest.mark.parametrize("text,intent", [
    ("לא אשלם מחר", Intent.DISPUTE), ("I won't pay tomorrow", Intent.DISPUTE),
    ("אף פעם לא אמרתי שאשלם מחר", Intent.UNKNOWN), ("אין לי סיכוי לשלם מחר", Intent.UNKNOWN),
    ("אין סיכוי שאספיק לשלם מחר", Intent.UNKNOWN), ("אין סיכוי שאני משלם", Intent.UNKNOWN),
])
def test_unchanged_non_promises(text, intent):
    assert _d(text).intent is intent
