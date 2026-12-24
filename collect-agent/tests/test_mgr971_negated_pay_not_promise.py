"""מנהל 971 · שארית 970 (ח) (🔴): שלילה שנקראה כהבטחה.

«I'm not paying tomorrow», «we're not paying tomorrow», «I ain't paying tomorrow» ⇒ נרשמו כהבטחה + השהיית תזכורות;
«לא אמרתי שאני אשלם מחר», «לא הבטחתי שאני אשלם מחר» (נושא מפורש) ⇒ הבטחה ל-9.11. עכשיו: סירוב ⇒ מחלוקת (כמו
«I won't pay tomorrow»), הכחשה ⇒ «הודעה שלא זיהיתי» (כמו «לא אמרתי שאשלם מחר»); המשך מזוהה אחרי הפסוקית הוא התשובה.
"""
from datetime import date

import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


REFUSALS = [
    "I'm not paying tomorrow", "I am not paying tomorrow", "I'm not paying on Friday", "we're not paying tomorrow",
    "we are not paying tomorrow", "we aren't paying tomorrow", "I ain't paying tomorrow",
    "I'm definitely not paying tomorrow", "I'm really not paying tomorrow", "I'm not transferring tomorrow",
    "no, I'm not paying tomorrow", "I'm not paying you tomorrow", "I'm not paying tomorrow, forget it",
    "I’m not paying tomorrow",
]


@pytest.mark.parametrize("text", REFUSALS)
def test_negated_paying_is_dispute_without_pause_date(text):
    d = _d(text)
    assert d.intent is Intent.DISPUTE, (d.intent, d.promise_date)
    assert d.promise_date is None and d.pause_until is None
    assert text[:40] in (d.owner_summary or "")   # הציטוט לבעל העסק — במילים של הלקוח


DENIALS = [
    "לא אמרתי שאני אשלם מחר", "לא אמרתי שאנחנו נשלם מחר", "לא אמרתי שאני משלם מחר", "לא הבטחתי שאני אשלם מחר",
    "אף פעם לא אמרתי שאני אשלם מחר", "מעולם לא הבטחתי שאני אשלם מחר", "לא אמרתי שאני אעביר מחר",
    "לא אמרתי לך שאני אשלם מחר", "לא אמרתי שאני אשלם", "לא כתבתי שאני אשלם מחר", "היי, לא אמרתי שאני אשלם מחר",
    "לא אמרתי שאני אשלם לפני יום שישי",
]


@pytest.mark.parametrize("text", DENIALS)
def test_negated_said_is_unknown_and_reminders_not_paused(text):
    d = _d(text)
    assert d.intent is Intent.UNKNOWN, (d.intent, d.promise_date)
    assert d.promise_date is None and d.pause_until is None
    assert text in (d.owner_summary or "")


@pytest.mark.parametrize("text,when", [
    ("I'm not paying tomorrow, I'll pay on Friday", date(2026, 11, 13)),
    ("I'm not paying tomorrow but I'll pay on Friday", date(2026, 11, 13)),
    ("I'm not paying today, I'm paying tomorrow", date(2026, 11, 9)),
    ("im not paying today, ill pay tomorrow", date(2026, 11, 9)),         # נעול ב-146: בלי גרשים, לא מחלוקת
    ("לא אמרתי שאני אשלם מחר, אשלם ביום שישי", date(2026, 11, 13)),      # היה: 9.11 — המועד שהוכחש
    ("לא אמרתי שאני אשלם מחר, אמרתי שאשלם ביום שישי", date(2026, 11, 13)),
])
def test_real_promise_after_negated_clause_wins(text, when):
    d = _d(text)
    assert d.intent is Intent.PROMISE and d.promise_date == when, (d.intent, d.promise_date)


def test_continuation_other_intents():
    assert _d("I'm not paying tomorrow, I already paid").intent is Intent.PAID_CLAIM
    assert _d("לא אמרתי שאני אשלם מחר, כבר שילמתי").intent is Intent.PAID_CLAIM
    assert _d("לא אמרתי שאני אשלם מחר. תסירו אותי").intent is Intent.OPT_OUT


@pytest.mark.parametrize("text,intent,when", [
    # ננעל שלא השתנה
    ("I'm paying tomorrow", Intent.PROMISE, date(2026, 11, 9)),
    ("I am paying tomorrow", Intent.PROMISE, date(2026, 11, 9)),
    ("אמרתי שאני אשלם מחר", Intent.PROMISE, date(2026, 11, 9)),
    ("לא, אמרתי שאני אשלם מחר", Intent.PROMISE, date(2026, 11, 9)),   # «לא,» תשובה, לא שלילה של «אמרתי»
    ("I won't pay tomorrow", Intent.DISPUTE, None),
    ("I'm not paying", Intent.DISPUTE, None),
    ("לא אמרתי שאשלם מחר", Intent.UNKNOWN, None),
    ("I'm not going to pay tomorrow", Intent.UNKNOWN, None),
    ("I'm not paying before Friday", Intent.UNKNOWN, None),
    ("אני לא משלם מחר", Intent.UNKNOWN, None),
])
def test_locked_unchanged(text, intent, when):
    d = _d(text)
    assert d.intent is intent and d.promise_date == when, (d.intent, d.promise_date)


@pytest.mark.xfail(strict=True, reason="שארית 971 (ב): ספק נקרא כהבטחה ל-9.11 — לא טופל")
def test_residue_not_sure_paying_is_not_promise():
    assert _d("I'm not sure I'm paying tomorrow").intent is not Intent.PROMISE
