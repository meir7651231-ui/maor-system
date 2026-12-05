"""מנהל 487 (הבא של 485/486): שלילה בסדר הפוך — «מחר אני לא יכולה», «tomorrow doesn't work».

לפני: ביטוי-המועד בא לפני השלילה ⇒ _NEG_DATE (שלילה ⇒ מועד) לא תפס ⇒ «רשמנו שהתשלום צפוי עד <המועד שנשלל>»,
והשלול גבר על החלופה («מחר אני לא יכולה, ביום ראשון כן» ⇒ מחר). עכשיו: ביטוי-מועד + (כינוי?) + שלילה + מילה מרשימה
סגורה / סוף-פסוקית ⇒ נמחק לפני החילוץ ⇒ חלופה נלקחת, ואם אין — אין הבטחה.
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
    "מחר אני לא יכולה", "מחר לא מתאים לי", "מחר זה לא טוב לי", "ב-15 לחודש אני לא יכולה", "מחר אין לי",
    "ביום ראשון לא נוח לי", "מחרתיים אי אפשר",
    "tomorrow doesn't work", "the 15th won't work for me", "Monday is not possible", "tomorrow I can't",
    "next week isn't good", "Friday is bad for me",
])
def test_reversed_negation_is_not_a_promise(text):
    assert _d(text) is None


@pytest.mark.parametrize(("text", "want"), [
    ("ביום ראשון אני לא יכולה, רק בשני", date(2027, 3, 29)),
    ("מחר לא, אבל ביום ראשון", date(2027, 3, 28)),
    ("מחר אני לא יכולה, ביום ראשון כן", date(2027, 3, 28)),
    ("tomorrow doesn't work, Monday", date(2027, 3, 29)),
    ("Monday I can't, Tuesday", date(2027, 3, 30)),
])
def test_alternative_wins_over_reversed_negation(text, want):
    assert _d(text) == want


@pytest.mark.parametrize(("text", "want"), [
    ("מחר אני לא שוכחת", date(2027, 3, 26)),           # «לא» + מילה מחוץ לרשימה ⇒ לא שלילת מועד
    ("אשלם מחר אם לא יהיה בעיה", date(2027, 3, 26)),   # «אם» עוצר
    ("עד מחר אני לא יכולה", date(2027, 3, 26)),        # «עד» = מתי כן
    ("אשלם מחר כי היום לא יכולה", date(2027, 3, 26)),
    ("I'll pay on the 15th not before", date(2027, 4, 15)),
    ("Monday I won't forget", date(2027, 3, 29)),
    ("until Monday I can't", date(2027, 3, 29)),
    ("tomorrow is fine", date(2027, 3, 26)),
    ("tomorrow, no problem", date(2027, 3, 26)),
    ("מחר בלי בעיה", date(2027, 3, 26)),
    ("מחר אשלם, לא יכולה היום", date(2027, 3, 26)),
    ("אשלם ב-15, לא לפני", date(2027, 4, 15)),
])
def test_positives_untouched(text, want):
    assert _d(text) == want


def test_source_guard_reversed_strip_wired():
    import inspect
    assert "_NEG_REV_RX" in inspect.getsource(conversation._strip_neg_now)
