"""מנהל 503 (מבקר 317🟠 X): שלילה / אזכור-עבר **אחרי** «עד/לפני/אחרי <חג>» ⇒ המופע לא נרשם כהבטחה."""
from __future__ import annotations

from dataclasses import replace
from datetime import date

import pytest

from app.conversation import respond
from evals.harness import build_ctx

TODAY = date(2027, 3, 25)
EREV = date(2027, 4, 21)


def _d(text):
    r = respond(text, replace(build_ctx({"state": "awaiting_date"}), today=TODAY))
    return r.requested_date or r.promise_date


@pytest.mark.parametrize("text", [
    "לפני פסח לא אוכל", "עד פסח אני לא יכולה", "לפני פסח אין לי כסף", "עד פסח לא", "לפני פסח זה לא אפשרי",
    "before Passover is impossible", "by Passover I can't", "before Passover won't work",
    "אחרי פסח לא אוכל", "after Passover I cannot", "לפני פסח שעבר", "אחרי פסח שעבר", "before Passover last year",
])
def test_trailing_negation_or_past_not_recorded(text):
    assert _d(text) not in (EREV, date(2027, 5, 5))


@pytest.mark.parametrize(("text", "want"), [
    ("לפני פסח, לא אחרי", EREV), ("אשלם עד פסח לא אשכח", EREV), ("by Passover, not later", EREV),
    ("before Passover not after", EREV), ("אשלם לפני פסח", EREV), ("by Passover", EREV),
])
def test_positive_unchanged(text, want):
    assert _d(text) == want
