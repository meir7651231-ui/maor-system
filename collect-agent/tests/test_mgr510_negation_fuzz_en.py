"""מנהל 510 (גבי מנוע): fuzz שלילה **באנגלית** — אותה שיטה של מבקר 322 AA, «עד מתי?», 25.3.2027.

לכל ביטוי זמן נלקח המועד שהמנתח נותן בניסוח חיובי («I'll pay <ביטוי>»), ואז 17 תבניות שלילה לפני + 13 אחרי.
ממצא = המועד השלול נרשם כהבטחה. לפני התיקון [מאומת]: **84 / 240 (35%)** — «no chance tomorrow», «I won't manage next
week», «I'm not sure I can on Sunday», «I don't intend to pay next month», «it won't work on the 15th», «impossible in a
week», «next week is out of the question», «tomorrow, sorry, no», כל «in a week …», «I can't make it after Passover».
תוקן בלקסיקון אחד (_NEG_HEAD_EN / _NEG_FILL_EN / _NEG_REV_EN_WORDS / _NEG_REV_EN_SORRY) ⇒ 0/240.
"""
from __future__ import annotations

from dataclasses import replace
from datetime import date

import pytest

from app.conversation import respond
from evals.harness import build_ctx

TODAY = date(2027, 3, 25)


def _d(text):
    r = respond(text, replace(build_ctx({"state": "awaiting_date"}), today=TODAY))
    return r.requested_date or r.promise_date


EXPRS = ("tomorrow", "on the 15th", "next week", "next month", "after Passover", "before Passover", "on Sunday",
         "in a week")
PRE = ("not {e}", "I can't {e}", "I cannot pay {e}", "no way {e}", "no chance {e}", "definitely not {e}",
       "I won't pay {e}", "I won't manage {e}", "we can't {e}", "I'm not sure I can {e}", "unfortunately not {e}",
       "I won't have money {e}", "I don't intend to pay {e}", "it won't work {e}", "impossible {e}",
       "I can't make it {e}", "not possible {e}")
POST = ("{e} no", "{e} I can't", "{e} doesn't work", "{e} won't work", "{e} is out of the question",
        "{e} is impossible", "{e} won't happen", "{e} I won't have money", "{e} I won't manage", "{e} not possible",
        "{e} is not good", "{e}, sorry, no", "{e} isn't realistic")


def test_positive_exprs_resolve():
    """תנאי לשער: כל ביטוי נפתר למועד בניסוח החיובי (אחרת ה-fuzz ריק ועובר בשקר)."""
    assert all(_d(f"I'll pay {e}") is not None for e in EXPRS)


def test_negation_fuzz_en_full_grid():
    bad = []
    for e in EXPRS:
        pos = _d(f"I'll pay {e}")
        bad += [t for t in (tp.format(e=e) for tp in PRE + POST) if (got := _d(t)) is not None and got == pos]
    assert bad == [], f"{len(bad)}/{len(EXPRS) * (len(PRE) + len(POST))}: {bad[:8]}"


@pytest.mark.parametrize(("text", "expected"), [
    ("no chance tomorrow, only on Sunday", date(2027, 3, 28)),
    ("I won't manage tomorrow, but next week yes", date(2027, 3, 28)),
    ("in a week is out of the question, next month", date(2027, 4, 10)),
    ("tomorrow, sorry, no. on Sunday", date(2027, 3, 28)),
])
def test_alternative_wins_over_negated(text, expected):
    assert _d(text) == expected


# ניסוחים חיוביים עם אותן מילים — לא נשללים (ביט-זהה לפני התיקון).
@pytest.mark.parametrize(("text", "expected"), [
    ("no problem, I'll pay tomorrow", date(2027, 3, 26)),
    ("no worries I'll pay tomorrow", date(2027, 3, 26)),
    ("no problem tomorrow", date(2027, 3, 26)),
    ("I'm sure I can pay tomorrow", date(2027, 3, 26)),
    ("don't worry I'll pay next week", date(2027, 3, 28)),
    ("I won't forget, tomorrow", date(2027, 3, 26)),
    ("not until after Passover", date(2027, 5, 5)),
    ("in a week is fine", date(2027, 4, 1)),
    ("in a week no problem", date(2027, 4, 1)),
    ("next week, no worries", date(2027, 3, 28)),
    ("by Passover, not later", date(2027, 4, 21)),
    ("tomorrow, sorry for the delay", date(2027, 3, 26)),
    ("I'll pay tomorrow, sorry", date(2027, 3, 26)),
    ("tomorrow no doubt", date(2027, 3, 26)),
    ("I'll pay in a week, not before", date(2027, 4, 1)),
    ("impossible to say, maybe next week", date(2027, 3, 28)),
    ("in a week, I won't forget", date(2027, 4, 1)),
])
def test_positive_phrasings_untouched(text, expected):
    assert _d(text) == expected
