"""מבקר 462 · WWWWWWWW 🔴 — כיסוי נוסף (גבי מנוע) מעל תיקון מנהל 710: קטין לפי כיתה / שכבה ⇒ minor + דחוף.
בקרות: תואר / «year 2 of» / תוכנית תשלומים / ב״ש / מורה / יוגה — לא קטין."""
from __future__ import annotations

from datetime import date

import pytest

from app.conversation import Context, Escalation, Intent, OwnerPolicy, respond

CTX = Context(today=date(2026, 12, 7), business="סטודיו נוגה", customer_name="דנה לוי",
              payment_link="https://pay.example/x", policy=OwnerPolicy(approval_mode="safe_auto"))

MINOR = ["אני בכיתה יא", 'אני בי"א', "אני בי״ב", "אני בכיתה שמינית", "אני בשכבה ט'", "אני עולה לכיתה ז'",
         "אני בשנה ב' בתיכון", "אני בחטיבת ביניים", "אני בכיתה יא, אבא ישלם מחר", "I'm a high school student",
         "I'm in year 9", "I'm in 10th grade", "im a middle schooler"]
NOT_MINOR = ["אני בשנה ב' בתואר", "I'm in year 2 of my degree", "I'm in year 3 of the plan", 'אני בב"ש, אשלם מחר',
             "אני מורה בכיתה יא", "אני בכיתה של יוגה", "אני בן 40"]


@pytest.mark.parametrize("text", MINOR)
def test_grade_minor_urgent(text):
    d = respond(text, CTX)
    assert d.intent is Intent.MINOR and d.escalate is Escalation.URGENT


@pytest.mark.parametrize("text", NOT_MINOR)
def test_not_minor(text):
    assert respond(text, CTX).intent is not Intent.MINOR
