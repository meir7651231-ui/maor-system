"""מנהל 511 (מבקר 323🟡 BB): «ב-15» + מילה חיובית מרשימה סגורה ⇒ 15.4 (היה UNKNOWN + כרטיס).

השלילה הצמודה נמחקת קודם (_strip_neg_now) ⇒ «לא ב-15», «ב-15 לא בטוח», «אין סיכוי ב-15» נשארים בלי מועד.
«לא» לבדו נלקח כמילת-תשובה רק עם פיסוק אחריו («לא, ב-15»); כל מה שמחוץ לרשימה ⇒ ללא שינוי.
"""
from __future__ import annotations

import re
from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest

from app.conversation import respond
from evals.harness import build_ctx

TODAY = date(2027, 3, 25)
D15 = date(2027, 4, 15)


def _r(text, state="awaiting_date"):
    return respond(text, replace(build_ctx({"state": state}), today=TODAY))


def _d(text, state="awaiting_date"):
    r = _r(text, state)
    return r.requested_date or r.promise_date


@pytest.mark.parametrize("text", [
    "אין בעיה ב-15", "ב-15 אין בעיה", "בלי לחץ, ב-15", "לא, ב-15", "ב-15 בטוח", "בטוח ב-15",
    "לא שכחתי, ב-15", "אצליח ב-15", "ב-15 זה אפשרי", "בהחלט, ב-15", "כמובן ב-15", "בטח, ב-15 לחודש",
    "no problem, on the 15th", "the 15th for sure", "no, on the 15th", "sure, by the 15th",
])
def test_positive_filler_around_bare_day(text):
    assert _d(text) == D15


@pytest.mark.parametrize("text", [
    "לא ב-15", "לא אצליח ב-15", "ב-15 לא בטוח", "ב-15 לא", "אין סיכוי ב-15", "ב-15 לא מתאים לי",
    "לא בטוח, ב-15", "אני לא חושב שאצליח ב-15", "not on the 15th", "on the 15th, sorry, no",
])
def test_negation_still_no_date(text):
    assert _d(text) is None


@pytest.mark.parametrize("text", ["אין בעיה 15", "בטוח 15", "no problem 15"])
def test_needs_marker(text):
    """יום בלי מילת-יחס («15» לבד) — מספר עמום; מילה חיובית לא הופכת אותו למועד."""
    assert _d(text) is None


def test_idle_state_untouched():
    """רק בתשובה ל«עד מתי?» / עדכון אחרי הבטחה — לא בהודעה ראשונה."""
    assert _d("אין בעיה ב-15", state="idle") is None   # ביט-זהה לבסיס (הודעה ראשונה — מסלול _date_only)
    assert _d("ב-15") == D15


def test_promised_state_update():
    assert _d("אין בעיה ב-15", state="promised") == D15


def test_source_guard_runs_after_negation_strip():
    src = Path(__file__).resolve().parents[1].joinpath("app/conversation.py").read_text(encoding="utf-8")
    body = src[src.index("def extract_date_ctx"):]
    assert body.index("_strip_neg_now(t") < body.index("_bare_day_positive(t")
    assert re.search(r'לא\(\?=\\s\*\[', src), "«לא» לבדו רק עם פיסוק אחריו"
