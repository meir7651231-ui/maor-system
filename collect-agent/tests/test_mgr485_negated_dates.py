"""מנהל 485 (מבקר 303🟠 G + 🟡): שלילת מועד כללית — מנגנון אחד במקום תיקון פר-מילה (E/F/G באותה משפחה).

שלילה צמודה (+ עד 3 מילות-מילוי מרשימה סגורה) ואחריה ביטוי מועד ⇒ הביטוי נמחק לפני החילוץ ⇒ חלופה באותה הודעה
נלקחת, ואם אין — שאלה. לא נוגע: «עד/until» (= המועד עצמו), «לפני/אחרי/יאוחר», פסיק אחרי «לא», «לא בעיה».
"""
from __future__ import annotations

from dataclasses import replace
from datetime import date

import pytest

from app import conversation
from app.conversation import respond
from evals.harness import build_ctx

TODAY = date(2027, 3, 25)   # חמישי


def _d(text: str, state: str = "awaiting_date"):
    r = respond(text, replace(build_ctx({"state": state}), today=TODAY))
    return r.requested_date or r.promise_date


@pytest.mark.parametrize("text", [
    "לא מחר", "לא היום ולא מחר", "not tomorrow", "לא מחרתיים", "לא בעוד שבוע", "לא ביום ראשון", "לא בשבוע הבא",
    "לא ב-15 לחודש", "not on the 15th", "לא אוכל לשלם בחודש הבא", "אני לא יכולה מחר", "can't pay tomorrow",
    "I won't be able to pay on Monday", "לא השבוע",
])
def test_negated_date_is_not_a_promise(text):
    assert _d(text) is None


@pytest.mark.parametrize(("text", "want"), [
    ("לא מחר, רק ביום ראשון", date(2027, 3, 28)),
    ("not tomorrow, Monday", date(2027, 3, 29)),
    ("לא מחר אני אשלם ביום ראשון", date(2027, 3, 28)),
    ("אשלם היום ולא מחר", date(2027, 3, 25)),
    ("אם לא היום אז מחר", date(2027, 3, 26)),
    ("לא ב-15, רק ב-20", date(2027, 4, 20)),
    ("לא ב-15 אלא ב-20", date(2027, 4, 20)),
    ("לא היום אלא ב-15", date(2027, 4, 15)),
])
def test_alternative_wins_over_negated(text, want):
    assert _d(text) == want


@pytest.mark.parametrize(("text", "want"), [
    ("לא עד סוף החודש", date(2027, 3, 31)),     # «לא לפני סוף החודש» — המועד עצמו
    ("לא יהיה לי עד מחר", date(2027, 3, 26)),   # עד = מתי יהיה
    ("no later than the 15th", date(2027, 4, 15)),
    ("לא בעיה אשלם מחר", date(2027, 3, 26)),
    ("לא, אשלם מחר", date(2027, 3, 26)),
    ("לא בטוחה, אולי מחר", date(2027, 3, 26)),
    ("אשלם מחר", date(2027, 3, 26)),
    ("I'll pay tomorrow", date(2027, 3, 26)),
    ("not later than friday", date(2027, 3, 26)),
])
def test_positives_untouched(text, want):
    assert _d(text) == want


def test_promised_state_alternative_also_taken():
    assert _d("לא ב-15, רק ב-20", "promised") == date(2027, 4, 20)


def test_source_guard_single_mechanism():
    # הגנת-מקור: שני מסלולי החילוץ עוברים דרך _strip_neg_now, והוא כולל את המנגנון הכללי
    assert conversation._strip_neg_now("לא מחר").strip(" ;") == ""
    assert "_NEG_DATE_RX" in conversation._strip_neg_now.__code__.co_names
