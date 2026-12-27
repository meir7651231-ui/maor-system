"""גבי מנוע 27.12 · מבקר 870 — הבטחה לחלק לא מכומת ⇒ הכרטיס אומר «חלק (הסכום לא צוין…)», לא התחייבות לכל החוב."""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

TAG = "partial_promise_unquantified"


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", ["אשלם חלק מחר", "אשלם מקדמה מחר", "אשלם קצת מחר", "I'll pay part tomorrow",
                                  "I'll pay some of it Friday", "אשלם חלק"])
def test_part_flagged_on_card(text):
    d = _d(text)
    assert TAG in d.tags and "חלק (הסכום לא צוין; היתרה נשארת פתוחה)" in d.owner_summary


@pytest.mark.parametrize("text", ["אשלם מחר", "אשלם מחר את החלק שלי", "I'll pay my part tomorrow",
                                  "I'll pay some time next week", "אשלם קצת מאוחר יותר מחר", "אשלם חצי מחר",
                                  "אשלם 300 מחר"])
def test_not_flagged(text):
    assert TAG not in _d(text).tags
