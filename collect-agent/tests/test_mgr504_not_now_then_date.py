"""מנהל 504 («הבא» 5 של 503): «can't pay this week, next week» = לא עכשיו, אבל כן במועד שנקב ⇒ הבטחה.

היה: cant_pay + הצעת פריסה בלי מועד (המועד שהלקוח נתן נבלע), ו«השבוע לא, שבוע הבא כן» / «not this week, next week»
בהודעה ראשונה ⇒ «לא ברור» (כרטיס לבעל העסק). עכשיו: פסוקית-שלילה של התקופה הקרובה בלבד (עכשיו/היום/השבוע/החודש)
נמחקת; מה שנשאר — בלי סיבת קושי, בלי היסוס, בלי פעולה אחרת (שיחה/קישור) — ונותן מועד אחרי היום ⇒ הבטחה.
"""
from __future__ import annotations

from dataclasses import replace
from datetime import date

import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

TODAY = date(2026, 11, 29)            # יום ראשון
NEXT_WEEK = date(2026, 12, 10)  # מבקר 745: «(ב)שבוע הבא» = במהלך השבוע ⇒ חמישי שלו (היה ראשון)


def _ask(text: str, state: str = "idle"):
    return respond(text, replace(build_ctx({"state": state}), today=TODAY))


@pytest.mark.parametrize("state", ["idle", "awaiting_date"])
@pytest.mark.parametrize(("text", "want"), [
    ("can't pay this week, next week", NEXT_WEEK),
    ("I can't pay this week, next week is fine", NEXT_WEEK),
    ("can't pay this week but next week", NEXT_WEEK),
    ("I can't pay this week, I'll pay next week", NEXT_WEEK),
    ("I can't pay this week. Next week.", NEXT_WEEK),
    ("not this week, next week", NEXT_WEEK),
    ("לא יכולה לשלם השבוע, בשבוע הבא", NEXT_WEEK),
    ("השבוע אני לא יכולה, שבוע הבא", NEXT_WEEK),
    ("השבוע לא, שבוע הבא כן", NEXT_WEEK),
    ("can't pay today, tomorrow", date(2026, 11, 30)),
    ("not today, tomorrow", date(2026, 11, 30)),
    ("לא יכולה לשלם החודש, ב-10 בחודש הבא", date(2026, 12, 10)),
])
def test_not_now_then_date_is_promise(text, want, state):
    d = _ask(text, state)
    assert d.intent == Intent.PROMISE, (text, d.intent)
    assert d.promise_date == want
    assert "רשמנו" in d.reply and "לפרוס" not in d.reply


@pytest.mark.parametrize("text", [
    "can't pay this week",                                   # בלי מועד ⇒ קושי כמו קודם
    "can't pay this week, maybe next week",                  # היסוס
    "השבוע לא יכולה, פוטרתי, אולי בחודש הבא",
    "can't pay this week, I lost my job, next week",         # סיבת קושי
    "I can't pay this week. Next week. I'm unemployed",
    "can't pay now, I'll call you tomorrow",                 # פעולה אחרת, לא תשלום
    "can't pay this week, let's talk next week",
    "can't pay this week, send me the link next week",
    "לא יכולה לשלם השבוע, תתקשרו אליי בשבוע הבא",
])
def test_unchanged_not_promise(text):
    d = _ask(text)
    assert d.intent != Intent.PROMISE, (text, d.intent)
    assert d.promise_date is None


def test_dispute_still_wins():
    d = _ask("I can't pay now, the invoice is wrong, next week")
    assert d.intent == Intent.DISPUTE


def test_hebrew_neutral_reply_unchanged():
    assert _ask("השבוע לא, נדבר בשבוע הבא").intent != Intent.PROMISE
