"""מנהל 519 («הבא» 2 של 512–518): «לא לפני פסח» / «not before Passover» = מהחג והלאה ⇒ כמו «אחרי פסח».

היה: שאלה («עד איזה תאריך בערך?») אחרי שהלקוח כבר נקב בגבול. הכרעה שמרנית: שבוע אחרי סוף החג (כמו 481) — לא
רודפים בתוך החג ולא לפני הגבול שנקבע. רק שלילה **צמודה**; «לא אוכל לשלם לפני פסח» (שלילה רחוקה) ללא שינוי.
"""
from __future__ import annotations

from dataclasses import replace
from datetime import date

import pytest

from app.conversation import Intent, State, holiday_after, holiday_before, normalize, respond
from evals.harness import build_ctx

TODAY = date(2027, 4, 12)          # פסח 22.4–28.4 ⇒ «אחרי» = 5.5
AFTER = date(2027, 5, 5)


def _ask(text, today=TODAY, state="awaiting_date"):
    return respond(text, replace(build_ctx({"state": state}), today=today))


@pytest.mark.parametrize("text", ["לא לפני פסח", "אשלם, לא לפני פסח", "ולא לפני הפסח", "לא קודם פסח",
                                  "not before Passover", "I'll pay, no earlier than Passover",
                                  "no sooner than the holidays"])
def test_not_before_resolves_like_after(text):
    want = (date(2027, 10, 30), "החגים") if "holidays" in text else (AFTER, "פסח")
    today = date(2027, 9, 1) if "holidays" in text else TODAY
    assert holiday_after(normalize(text), today) == want
    assert holiday_before(normalize(text), today) is None   # לא «ערב החג»


@pytest.mark.parametrize(("text", "today"), [
    ("לא לפני פסח", date(2026, 12, 1)),           # רחוק ⇒ מעורפל (שאלה)
    ("לא לפני חנוכה", date(2026, 12, 1)),         # לא בטבלה
    ("לא לפני פסח שעבר", TODAY),                  # אזכור עבר
    ("לא לפני פסח לא אוכל", TODAY),               # שלילה אחרי הביטוי
    # מנהל 523: «לא אוכל לשלם לפני פסח» (שלילה רחוקה) נפתר עכשיו — ראו test_mgr523_far_neg_before_holiday.
])
def test_not_resolved(text, today):
    assert holiday_after(normalize(text), today) is None


def test_flow_records_after_holiday_with_owner_check():
    r = _ask("לא לפני פסח")
    assert r.requested_date == AFTER and "אחרי פסח (עד" in r.reply and "עד איזה תאריך" not in r.reply
    assert "ערב" not in r.reply


def test_flow_within_limit_promised():
    r = _ask("I'll pay, not before Passover", today=date(2027, 4, 26), state="idle")
    assert r.intent == Intent.PROMISE and r.next_state == State.PROMISED
    assert r.promise_date == AFTER and "אחרי פסח (עד" in r.reply


def test_positive_routes_unchanged():
    assert holiday_before(normalize("אשלם לפני פסח"), TODAY) == (date(2027, 4, 21), "פסח")
    assert holiday_after(normalize("אשלם אחרי פסח"), TODAY) == (AFTER, "פסח")
    assert holiday_after(normalize("לא אחרי פסח"), TODAY) is None


def test_source_guard():
    import inspect

    import app.conversation as c
    assert "_HOLIDAY_NOT_BEFORE_RX_HE" in inspect.getsource(c.holiday_after)
