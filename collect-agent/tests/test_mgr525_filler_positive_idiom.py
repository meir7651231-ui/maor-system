"""מנהל 525 — מבקר 334: 🟠 JJ תואר-מילוי בתוך שלילה הפוכה · 🟡 KK ביטוי חיובי עם «בלי/אין/לא».

JJ: «מחר זה **פשוט** לא יקרה» ⇒ נרשם מחר. `_NEG_ADV_HE` — עד שני תוארי-חיזוק מרשימה סגורה בין הכינוי לשלילה
     (487 `_NEG_REV_HE` ו-503 `_HOLIDAY_TAIL_NEG_HE`).
KK: «אוכל בלי בעיה לשלם לפני פסח» / «אין לי שום בעיה לשלם ב-15» / «לא אשכח לשלם לפני פסח» ⇒ אין מועד.
     `_POS_IDIOM_PAY_HE_RX` ב-normalize: ביטוי חיובי + «לשלם/להעביר» + פותח-מועד ⇒ «אשלם».
"""
from __future__ import annotations

from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest

from app.conversation import _FINALS, Intent, _pos_idiom_pay_he, respond
from evals.harness import build_ctx

TODAY = date(2027, 3, 25)
TOMORROW, NEXT_WEEK, EVE, D15 = date(2027, 3, 26), date(2027, 3, 28), date(2027, 4, 21), date(2027, 4, 15)


def _r(text, state="awaiting_date"):
    return respond(text, replace(build_ctx({"state": state}), today=TODAY))


def _d(text, state="awaiting_date"):
    r = _r(text, state)
    return r.requested_date or r.promise_date


@pytest.mark.parametrize("state", ["awaiting_date", "idle"])
@pytest.mark.parametrize(("text", "negated"), [
    ("מחר זה פשוט לא יקרה", TOMORROW), ("מחר זה באמת לא מתאים לי", TOMORROW), ("מחר זה ממש לא יעבוד", TOMORROW),
    ("מחר זה בטוח לא יקרה", TOMORROW), ("בשבוע הבא זה כנראה לא יקרה", NEXT_WEEK),
    ("בשבוע הבא אני פשוט לא יכולה", NEXT_WEEK), ("לפני פסח זה פשוט לא יקרה", EVE),
    ("לפני פסח זה ממש לא יקרה", EVE), ("אחרי פסח זה פשוט לא יקרה", date(2027, 5, 5)),
    ("מחר זה פשוט ממש לא יקרה", TOMORROW),
])
def test_filler_adverb_keeps_negation(text, negated, state):
    assert _d(text, state) != negated


def test_filler_negation_falls_to_alternative():
    assert _d("מחר זה באמת לא מתאים לי, רק ביום ראשון") == NEXT_WEEK


@pytest.mark.parametrize(("text", "want"), [
    ("מחר זה פשוט לא בעיה", TOMORROW),          # «בעיה» אינה מילת-המשך של השלילה ⇒ חיובי
    ("מחר פשוט לא אשכח", TOMORROW), ("מחר בטוח אשלם", TOMORROW),
])
def test_positive_with_adverb_untouched(text, want):
    assert _d(text) == want


@pytest.mark.parametrize("state", ["awaiting_date", "idle"])
@pytest.mark.parametrize(("text", "want"), [
    ("אוכל בלי בעיה לשלם לפני פסח", EVE), ("אין לי שום בעיה לשלם לפני פסח", EVE), ("לא אשכח לשלם לפני פסח", EVE),
    ("אין לי שום בעיה לשלם ב-15", D15), ("אוכל בלי בעיה לשלם ב-15", D15), ("לא אשכח לשלם ב-15", D15),
    ("לא אשכח לשלם מחר", TOMORROW), ("אין לי בעיה לשלם את זה בשבוע הבא", date(2027, 4, 1)),
    ("לא תהיה בעיה להעביר עד ה-15", D15),
])
def test_positive_idiom_resolves(text, want, state):
    assert _d(text, state) == want
    assert _r(text, state).intent == Intent.PROMISE


@pytest.mark.parametrize("text", [
    "אין בעיה לשלם", "לא אשכח", "בלי בעיה",                   # בלי מועד אחריו ⇒ לא נוגע
    "לא אוכל לשלם לפני פסח",                                  # שלילה אמיתית (523) — לא ביטוי חיובי
    "אין לי כסף לשלם ב-15",
])
def test_rewrite_scope(text):
    assert _pos_idiom_pay_he().search(text.translate(_FINALS)) is None


def test_real_negation_unchanged():
    assert _d("לא אוכל לשלם לפני פסח") == date(2027, 5, 5)     # 523
    assert _d("לפני פסח זה לא יקרה") is None


def test_source_guard():
    src = (Path(__file__).resolve().parents[1] / "app" / "conversation.py").read_text(encoding="utf-8")
    assert "_NEG_ADV_HE + _NEG_REV_HEAD_HE" in src and src.count("_NEG_ADV_HE + ") == 2
    assert '_POS_IDIOM_PAY_HE_RX.sub("אשלמ ", t)' in src
