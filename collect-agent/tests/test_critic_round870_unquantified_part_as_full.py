"""מבקר 870 · hhhhhhhhhhhhhhhhhhhhhhh 🟠: הבטחה לחלק לא-מכומת («אשלם חלק מחר») ⇒ «התחייב/ה לשלם» כאילו כל החוב.

«אשלם חצי / רבע / שליש / 50% מחר» ⇒ partial עם סכום (תקין). אבל «אשלם חלק מחר» / «חלק מהסכום מחר» / «I will pay part of
it tomorrow» / «אשלם מקדמה מחר» ⇒ PROMISE «דנה כהן התחייב/ה לשלם עד 9.11» בלי partial — הבעלים מצפה ל-1,200 ₪, והלקוח
אמר במפורש שישלם רק חלק (כמו partial_amount_unknown בטענת-תשלום).
בקרות: «אשלם חצי מחר» / «אשלם רבע מחר» ⇒ partial.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

CASES = ["אשלם חלק מחר", "אשלם חלק מהסכום מחר", "I will pay part of it tomorrow", "אשלם מקדמה מחר"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="hhhhhhhhhhhhhhhhhhhhhhh: «אשלם חלק מחר» ⇒ התחייבות מלאה")
@pytest.mark.parametrize("text", CASES)
def test_unquantified_part_flagged(text):
    d = _d(text)
    head = d.owner_summary.split("ההודעה")[0]
    assert "partial_promise" in d.tags or "חלק" in head, (d.tags, head[:90])


@pytest.mark.parametrize("text", ["אשלם חצי מחר", "אשלם רבע מחר"])
def test_control(text):
    assert "partial_promise" in _d(text).tags
