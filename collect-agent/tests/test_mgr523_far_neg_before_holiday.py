"""מנהל 523 («הבא» 5 של 522): שלילה רחוקה לפני חג — «לא אוכל לשלם לפני פסח» / «I can't pay before Passover».

= רק מהחג והלאה, כמו «לא לפני פסח» (519) ⇒ שבוע אחרי סוף החג. היה: שאלה «עד איזה תאריך?» (עברית) או cant_pay + הצעת
פריסה (אנגלית, ו«לא יכולה להעביר את זה לפני פסח»). גבולות: «עד פסח» / «until Passover» ⇒ שאלה (שמרני, 502); סיבת קושי
⇒ cant_pay; «ולא אחרי» / «שעבר» ⇒ לא נפתר; חג רחוק (מעבר ל-60 יום) ⇒ שאלה.
"""
from __future__ import annotations

from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

TODAY = date(2027, 3, 25)
AFTER_PESACH = date(2027, 5, 5)


def _r(text, today=TODAY, state="awaiting_date"):
    return respond(text, replace(build_ctx({"state": state}), today=today))


def _d(r):
    return r.requested_date or r.promise_date


@pytest.mark.parametrize("state", ["awaiting_date", "idle"])
@pytest.mark.parametrize("text", [
    "לא אוכל לשלם לפני פסח", "לא אוכל לפני פסח", "אני לא יכולה להעביר את זה לפני פסח", "לא יכולה לשלם לפני פסח",
    "לא נוכל לסדר את החוב לפני פסח", "לא יהיה לי כסף לפני פסח", "אני לא מצליחה לשלם לפני הפסח",
    "I can't pay before Passover", "we won't be able to pay this before Passover", "I'm unable to pay before Pesach",
])
def test_far_negation_before_holiday_resolves_after(text, state):
    r = _r(text, state=state)
    assert r.intent == Intent.PROMISE
    assert _d(r) == AFTER_PESACH
    assert "אחרי פסח" in r.reply


@pytest.mark.parametrize("text", [
    "לא אוכל לשלם עד פסח", "I can't pay until Passover",
    "לא אוכל לשלם לפני פסח ולא אחרי", "לא אוכל לשלם לפני פסח שעבר",
])
def test_boundaries_stay_question(text):
    r = _r(text)
    assert _d(r) is None
    assert "אחרי פסח (עד" not in (r.reply or "")


@pytest.mark.parametrize("text", [
    "לא יכולה לשלם לפני פסח, פוטרתי", "לא יכולה לשלם לפני פסח אין לי כסף", "I can't pay before Passover, I lost my job",
])
def test_hardship_keeps_cant_pay(text):
    assert _r(text).intent == Intent.CANT_PAY


@pytest.mark.parametrize("text", ["לא אוכל לשלם לפני פסח", "I can't pay before Passover"])
def test_far_holiday_stays_vague(text):
    assert _d(_r(text, today=date(2026, 12, 1))) is None


def test_source_guard():
    src = (Path(__file__).resolve().parents[1] / "app" / "conversation.py").read_text(encoding="utf-8")
    assert "_HOLIDAY_FAR_NEG_HE" in src and "_HOLIDAY_FAR_NEG_EN" in src
