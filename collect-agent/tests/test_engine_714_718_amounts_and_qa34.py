"""גבי מנוע (Grok 20.12): מבקר 714–718 + QA #34 a6/a7 — מקרי-גבול מעבר לבדיקות המבקר.

- 718: גרש כמפריד-אלפים גם עם פיסוק אחריו ובמיליונים.
- 716: «רבע אלף» / «half a thousand».
- 717: «two twenty» אחרי «at» (שעה) לא הופך לסכום.
- 715: נמען שהוא העסק («to you» / «לכם») נשאר יתרה.
- 714: «שילמתי 300» בלי עודף נשאר חלקי.
- QA #34: יום-בשבוע / «בשבוע שעבר» לפני היתרה ⇒ ❔; «את היתרה ביום ראשון» (בלי סכום) ⇒ הבטחה ליתרה.
"""
from __future__ import annotations

import pytest

from app.conversation import normalize, respond
from evals.harness import build_ctx


def _d(t):
    return respond(t, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("t,amt", [("שילמתי 1'200.", 120000), ("I paid 1'200, thanks", 120000),
                                   ("שילמתי 1’000!", 100000)])
def test_718_apostrophe_with_punctuation(t, amt):
    assert _d(t).paid_agorot == amt, t


def test_718_millions_and_not_dates():
    assert "1,200,000" in normalize("1'200'000")
    assert "," not in normalize("שעה 5'30")   # גרש בלי 3 ספרות אחריו — לא נוגעים


@pytest.mark.parametrize("t,amt", [("שילמתי רבע אלף", 25000), ("I paid half a thousand", 50000),
                                   ("שילמתי חצי אלף", 50000)])
def test_716_fraction_of_thousand(t, amt):
    assert _d(t).paid_agorot == amt, t


def test_717_time_not_amount():
    assert "220" not in normalize("I'll pay at two twenty")


@pytest.mark.parametrize("t", ["I paid, I still owe 300 to you", "שילמתי, נשאר לי 300 לשלם לכם"])
def test_715_business_recipient_stays_remainder(t):
    assert "partial" in _d(t).tags, t


def test_714_plain_partial_unchanged():
    d = _d("שילמתי 300")
    assert "partial" in d.tags and d.paid_agorot == 30000 and "overpaid_claim" not in d.tags


@pytest.mark.parametrize("t", ["שילמתי ביום ראשון היתרה 300", "שילמתי בשבוע שעבר היתרה 300",
                               "העברתי את היתרה היום 300", "שילמתי את היתרה היום 300"])
def test_qa34_balance_ambiguous(t):
    d = _d(t)
    assert "balance_ambiguous" in d.tags and d.paid_agorot is None, (t, d.tags)


def test_qa34_future_rest_still_promise():
    d = _d("שילמתי, את היתרה ביום ראשון")
    assert "rest_promised" in d.tags and "balance_ambiguous" not in d.tags
