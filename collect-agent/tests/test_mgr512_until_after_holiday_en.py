"""מנהל 512 («הבא» 2 של 510/511): «I can't pay until after Passover» ⇒ הבטחה לאחרי פסח.

לפני: «I can't pay until after Passover» / «can't pay till after the holidays» ⇒ cant_pay + הצעת פריסה בלי מועד — אבל
בעברית «לא אוכל לשלם עד אחרי פסח» כבר נפתר לאחרי פסח (481). _DEFER_UNTIL (498) קיבל רק פותח-מועד אחרי «until»; עכשיו
גם «after <חג>». לא נוגע: סיבת קושי באותה הודעה (cant_pay), «can't pay after Passover» (שלילה של המועד), חג שלא בטבלה
(חנוכה), «until Monday» (498 ביט-זהה). חג רחוק ⇒ הבטחה בלי מועד ⇒ שאלה (כמו בעברית).
"""
from __future__ import annotations

from dataclasses import replace
from datetime import date

import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

TODAY = date(2027, 3, 25)
AFTER_PESACH = date(2027, 5, 5)   # שביעי של פסח 28.4 + 7


def _r(text: str, state: str, today: date = TODAY):
    return respond(text, replace(build_ctx({"state": state}), today=today))


@pytest.mark.parametrize("state", ["idle", "awaiting_date"])
@pytest.mark.parametrize("text", [
    "I can't pay until after Passover",
    "I cant pay till after Passover",
    "I cannot pay until after the holidays",
    "I cannot pay till right after the holidays",
    "We can't pay until after Pesach",
    "I'm unable to pay until after Passover",
    "I won't be able to pay until after Passover",
    "Sorry, I can't pay it until after Passover.",
])
def test_until_after_holiday_is_promise(text, state):
    r = _r(text, state)
    assert r.intent == Intent.PROMISE
    assert r.requested_date == AFTER_PESACH
    assert "אחרי פסח" in r.reply


@pytest.mark.parametrize("text", [
    "לא אוכל לשלם עד אחרי פסח",     # העברית — ממנה נגזרה ההתנהגות (481/509)
    "I can't pay until after Passover",
])
def test_same_as_hebrew(text):
    he = _r("לא אוכל לשלם עד אחרי פסח", "awaiting_date")
    r = _r(text, "awaiting_date")
    assert (r.intent, r.requested_date, r.promise_date) == (he.intent, he.requested_date, he.promise_date)


@pytest.mark.parametrize("text", [
    "I can't pay until after Passover, I lost my job",
    "I can't pay until after Passover because I'm broke",
    "I can't pay after Passover",            # שלילת המועד עצמו — לא דחייה
    "I can't pay until after Hanukkah",      # לא בלוח החגים ⇒ ללא שינוי
])
def test_unchanged_cant_pay(text):
    for state in ("idle", "awaiting_date"):
        r = _r(text, state)
        assert r.intent == Intent.CANT_PAY and r.requested_date is None


def test_far_holiday_asks_like_hebrew():
    r = _r("We can't pay until after Sukkot", "awaiting_date")
    he = _r("לא נוכל לשלם עד אחרי סוכות", "awaiting_date")
    assert r.intent == Intent.PROMISE and r.requested_date is None and r.promise_date is None
    assert (he.intent, he.requested_date) == (r.intent, r.requested_date)


def test_until_monday_unchanged():
    r = _r("I can't pay until Monday", "idle")
    assert r.intent == Intent.PROMISE and r.promise_date == date(2027, 3, 29)


def test_source_guard():
    import inspect

    import app.conversation as c
    src = inspect.getsource(c)
    i = src.index("_DEFER_UNTIL = (")
    assert "מנהל 512" in src and "_HOLIDAY_AFTER_EN" in src[i:i + 900]
