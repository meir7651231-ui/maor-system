"""מנהל 498 («הבא» מ-485…497): «I can't pay until Monday» ⇒ שני · «ולא לפני» כמשלים.

לפני: «I can't pay until Monday» / «לא יכולה לשלם עד יום שני» / «can't pay before the 15th» ⇒ cant_pay + הצעת פריסה
בלי מועד (דחייה למועד ≠ קושי), «I won't be able to pay until Monday» בהודעה ראשונה ⇒ «לא ברור», ו«אשלם ב-15 ולא
לפני» / «ב-15 ולא לפני» ⇒ «עד איזה תאריך?» / «לא ברור». עכשיו ⇒ הבטחה למועד שנאמר. סיבת קושי באותה הודעה ⇒ cant_pay
נשאר; «until this is fixed» (מחלוקת) / «until I get paid» / «לא לפני ה-15» לבד — לא נוגעים.
"""
from __future__ import annotations

from dataclasses import replace
from datetime import date

import pytest

from app.conversation import Intent, normalize, respond
from evals.harness import build_ctx

TODAY = date(2027, 3, 25)   # חמישי
MON = date(2027, 3, 29)
D15 = date(2027, 4, 15)


def _r(text: str, state: str):
    return respond(text, replace(build_ctx({"state": state}), today=TODAY))


@pytest.mark.parametrize("state", ["idle", "awaiting_date"])
@pytest.mark.parametrize(("text", "want"), [
    ("I can't pay until Monday", MON),
    ("I cannot pay until Monday", MON),
    ("I won't be able to pay until Monday", MON),
    ("can't pay before Monday", MON),
    ("I can't pay until the 15th", D15),
    ("לא יכולה לשלם עד יום שני", MON),
    ("לא יכולה לשלם לפני יום שני", MON),
    ("אני לא יכול לשלם לפני ה-15", D15),
    ("לא אוכל לשלם לפני ה-15 לחודש", D15),
    ("אשלם ב-15 ולא לפני", D15),
    ("ב-15 ולא לפני", D15),
    ("רק ב-15, לא לפני", D15),
    ("אשלם ביום שני ולא לפני כן", MON),
])
def test_deferral_is_promise_with_date(text, want, state):
    r = _r(text, state)
    assert r.intent == Intent.PROMISE, (text, r.intent)
    assert (r.requested_date or r.promise_date) == want
    assert r.reply and "פרוס" not in r.reply


@pytest.mark.parametrize("text", [
    "I can't pay until the 15th, I lost my job",
    "I can't pay until Monday because I'm broke",
    "לא יכולה לשלם עד ה-15, פוטרתי",
    "I can't pay until I get paid",          # אין מועד אחרי until
    "לא יכולה לשלם עד שתיכנס המשכורת",
])
def test_hardship_stays_cant_pay(text):
    assert _r(text, "idle").intent == Intent.CANT_PAY


def test_dispute_until_fixed_untouched():
    assert _r("I'm not paying until this is fixed", "idle").intent == Intent.DISPUTE


def test_not_before_with_date_after_untouched():
    # «לא לפני ה-15» (מועד אחרי) = «ב-15 או אחריו». מנהל 521 (מבקר 331🟡): היה כרטיס — עכשיו «ב-15» (כמו «not before
    # the 15th»); זנב «ולא לפני» בלי מועד ממשיך להימחק (למטה).
    assert _r("לא לפני ה-15", "idle").intent == Intent.PROMISE
    assert normalize("לא לפני ה-15") == "ב-15"


def test_not_before_tail_stripped_only_at_clause_end():
    assert normalize("אשלם ב-15 ולא לפני") == "אשלמ ב-15"
    assert normalize("אשלם ב-15, לא לפני.") == "אשלמ ב-15."
    assert "לא לפני" in normalize("לא לפני")            # הודעה שכולה «לא לפני» — אין מה להשלים
