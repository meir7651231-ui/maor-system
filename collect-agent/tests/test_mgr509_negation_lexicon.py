"""מנהל 509 (מבקר 322🟠 AA): לקסיקון שלילה אחד לכל ביטויי הזמן — הגנות מפני שלילת-יתר.

התיקון הוסיף ראשי-שלילה («אין סיכוי», «בלתי אפשרי») ומילות-מילוי («אצליח», «מסתדר», «בטוח שאוכל», «יקרה») ללקסיקון
המשותף. כאן: (א) ניסוחים **חיוביים** עם אותן מילים לא נשללים; (ב) השלול לא גובר על חלופה באותה הודעה; (ג) הלקסיקון
אכן משותף — כל התבניות בונות עליו (הגנת-מקור), כדי שהרחבה הבאה לא תיצור שוב רשימה נפרדת.
"""
from __future__ import annotations

import inspect
from dataclasses import replace
from datetime import date

import pytest

import app.conversation as conv
from app.conversation import respond
from evals.harness import build_ctx

TODAY = date(2027, 3, 25)
TOMORROW, SUNDAY, IN_WEEK = date(2027, 3, 26), date(2027, 3, 28), date(2027, 4, 1)


def _d(text):
    r = respond(text, replace(build_ctx({"state": "awaiting_date"}), today=TODAY))
    return r.requested_date or r.promise_date


@pytest.mark.parametrize("text", [
    "אשלם מחר", "אני בטוח שאוכל מחר", "אצליח מחר", "מחר זה יקרה", "מחר מסתדר לי", "לא בעיה אשלם מחר",
    "אין בעיה, מחר", "אין לי בעיה לשלם מחר",
])
def test_positive_wording_not_negated(text):
    assert _d(text) == TOMORROW, text


@pytest.mark.parametrize(("text", "want"), [
    ("מחר בלתי אפשרי, רק ביום ראשון", SUNDAY),
    ("אין סיכוי מחר, אולי ביום ראשון", SUNDAY),
    ("לא אצליח מחר אבל בעוד שבוע כן", IN_WEEK),
    ("מחר זה לא יקרה, ביום ראשון", SUNDAY),
    ("לא מסתדר לי מחר, רק ביום ראשון", SUNDAY),
])
def test_negated_loses_to_alternative(text, want):
    assert _d(text) == want, text


def test_holiday_after_distant_negation_unchanged():
    # «עד» מפריד ⇒ השלילה על «לשלם עד», לא על «אחרי פסח» (481/301 E) — נשאר אחרי פסח
    assert _d("לא אוכל לשלם עד אחרי פסח") == _d("אשלם אחרי פסח") is not None
    # שלילה צמודה (+ מילות-מילוי) ⇒ לא נרשם
    for t in ("לא אוכל אחרי פסח", "לא יהיה לי כסף אחרי פסח", "אין סיכוי אחרי פסח"):
        assert _d(t) != _d("אשלם אחרי פסח"), t


def test_single_shared_lexicon_source_guard():
    src = inspect.getsource(conv)
    for name in ("_NEG_NOW = ", "_NEG_DATE = ", "_HOLIDAY_AFTER_NEG_HE = "):
        line = src[src.index(name):src.index(name) + 120]
        assert "_NEG_HEAD_HE" in line, name
    for name in ("_NEG_REV_HE = ", "_HOLIDAY_TAIL_NEG_HE = "):
        block = src[src.index(name):src.index(name) + 400]
        assert "_NEG_REV_HEAD_HE" in block, name
    assert "אצליח" in conv._NEG_NOW_FILL_HE and "בלתי" in conv._NEG_REV_HEAD_HE
