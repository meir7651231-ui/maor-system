"""מנהל 505 («הבא» 5 של 504): «not this week but next» / «לא השבוע, הבא» — «הבא» בלי שם עצם.

היה: «לא ברור» (כרטיס לבעל העסק) / cant_pay + הצעת פריסה — כי אחרי מחיקת פסוקית השלילה נשאר «but next» בלי מועד.
עכשיו: «next» / «the next one» / «הבא» / «בבא» יתום מקבל את היחידה מהשלילה (שבוע/חודש) ⇒ הבטחה עם המועד.
"""
from __future__ import annotations

from dataclasses import replace
from datetime import date

import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

TODAY = date(2026, 11, 29)            # יום ראשון
NEXT_WEEK = date(2026, 12, 10)  # מבקר 745: «(ב)שבוע הבא» = במהלך השבוע ⇒ חמישי שלו (היה ראשון)
NEXT_MONTH = date(2026, 12, 10)       # ברירת המחדל הקיימת ל«בחודש הבא» (כמו 504)


def _ask(text: str, state: str = "idle"):
    return respond(text, replace(build_ctx({"state": state}), today=TODAY))


@pytest.mark.parametrize("state", ["idle", "awaiting_date"])
@pytest.mark.parametrize(("text", "want"), [
    ("not this week but next", NEXT_WEEK),
    ("not this week, but next", NEXT_WEEK),
    ("Not this week but next.", NEXT_WEEK),
    ("not this week but the next one", NEXT_WEEK),
    ("can't pay this week but next", NEXT_WEEK),
    ("not this month but next", NEXT_MONTH),
    ("I can't pay this month but next", NEXT_MONTH),
    ("לא השבוע, הבא", NEXT_WEEK),
    ("השבוע לא, בבא", NEXT_WEEK),
    ("לא השבוע אבל הבא", NEXT_WEEK),
    ("לא החודש, הבא", NEXT_MONTH),
])
def test_bare_next_takes_unit_from_negation(text, want, state):
    d = _ask(text, state)
    assert d.intent == Intent.PROMISE, (text, d.intent)
    assert d.promise_date == want
    assert "רשמנו" in d.reply and "לפרוס" not in d.reply


@pytest.mark.parametrize("text", [
    "not this week, maybe next",                 # היסוס
    "not this week but next, I lost my job",     # סיבת קושי
    "not this week but next year",               # «next» עם שם עצם אחר — לא ממציאים
    "not this week but next monday",
    "not today but next",                        # אין יחידה (היום/עכשיו)
    "can't pay this week, call me next",         # פעולה אחרת
])
def test_unchanged_not_promise_with_date(text):
    d = _ask(text)
    bad = d.intent == Intent.PROMISE and d.promise_date in (NEXT_WEEK, NEXT_MONTH)
    assert not bad, (text, d.intent, d.promise_date)


@pytest.mark.parametrize("text", ["לא השבוע אלא בשבוע הבא", "השבוע לא, שבוע הבא כן", "can't pay this week, next week"])
def test_504_unchanged(text):
    d = _ask(text)
    assert d.intent == Intent.PROMISE and d.promise_date == NEXT_WEEK
