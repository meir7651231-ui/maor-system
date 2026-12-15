"""מנהל 814 (מבקר 604 · AAAAAAAAAAAAAA): עוגן רחוק / לא מפוענח + יום בשבוע ⇒ היום-בשבוע לא נפתר לשבוע הזה.

הבאג: «אשלם אחרי פסח, ביום ראשון» (בנובמבר) ⇒ הבטחה «עד יום ראשון 15.11», בלי כרטיס — תזכורות חודשים לפני המועד
שהלקוחה נקבה. התיקון: `extract_date_ctx` מפענח את ההודעה בלי היום-בשבוע כשיש עוגן רחוק; אין תאריך ⇒ מעורפל (שואלים).
"""
from dataclasses import replace
from datetime import date

import pytest

from app.conversation import Escalation, far_anchor_with_weekday, normalize, respond
from evals.harness import build_ctx


def _d(t, st="idle", today=None):
    ctx = build_ctx({"total": 120000, "name": "דנה כהן", "state": st})
    if today:
        ctx = replace(ctx, today=date.fromisoformat(today))
    return respond(t, ctx)


FAR = ["אשלם בפסח ביום ראשון", "אשלם ביום שלישי אחרי חנוכה", "אשלם בטבת ביום שני",
       "אשלם רק בשנה הבאה, ביום רביעי", "אשלם לקראת פורים ביום חמישי",
       "I'll pay next year on a Friday", "I will pay on Tuesday after Passover",
       "I'll pay after the holidays, on Sunday", "I'll pay by Hanukkah, on a Thursday",
       "I'll pay on a Monday in the new year"]


@pytest.mark.parametrize("t", FAR)
def test_far_anchor_with_weekday_is_not_a_promise_for_this_week(t):
    d = _d(t)
    assert d.promise_date is None, (d.promise_date, d.tags)
    assert "vague_date" in d.tags
    assert "עד איזה תאריך" in d.reply   # שואלים, לא מנחשים


@pytest.mark.parametrize("t", ["אחרי פסח ביום ראשון", "אחרי חנוכה, ביום שני", "after Purim, on a Monday",
                               "בשנה הבאה ביום שישי"])
def test_awaiting_date_far_anchor_with_weekday_gets_owner_card(t):
    d = _d(t, "awaiting_date")
    assert d.promise_date is None
    assert d.escalate != Escalation.NONE   # בעל העסק רואה את התשובה (vague_again / far_holiday / «לא זיהיתי»)


# נשאר כמו שהיה — יום בשבוע בלי עוגן רחוק
@pytest.mark.parametrize("t,exp", [("אשלם ביום ראשון", date(2026, 11, 15)), ("I'll pay on Monday", date(2026, 11, 9)),
                                   ("אשלם ביום שישי, אחרי המשכורת", date(2026, 11, 13)),
                                   ("אשלם ביום חמישי", date(2026, 11, 12))])
def test_plain_weekday_unchanged(t, exp):
    d = _d(t)
    assert d.promise_date == exp and d.escalate == Escalation.NONE


@pytest.mark.parametrize("t", ["שלישי הבא", "next tuesday"])
def test_locked_262_bare_next_weekday_in_awaiting_date_still_only_asks(t):
    d = _d(t, "awaiting_date")
    assert d.escalate == Escalation.NONE and "vague_again" not in d.tags


def test_explicit_date_next_to_anchor_and_weekday_wins():
    d = _d("אשלם אחרי חנוכה ביום ראשון 20.12")
    assert d.requested_date == date(2026, 12, 20), (d.promise_date, d.requested_date)   # מעל 14 יום ⇒ «בדוק ואשר»
    assert "promise_over_limit" in d.tags


def test_near_holiday_after_with_weekday_uses_holiday_date_not_this_week():
    """פסח 2027: 22–28.4. ב-1.4 «אחרי פסח, ביום ראשון» ⇒ אחרי החג (481), לא ראשון 4.4."""
    plain = _d("אשלם אחרי פסח", today="2027-04-01")
    d = _d("אשלם אחרי פסח, ביום ראשון", today="2027-04-01")
    assert plain.requested_date or plain.promise_date
    assert (d.requested_date or d.promise_date) == (plain.requested_date or plain.promise_date)
    assert (d.requested_date or d.promise_date) > date(2027, 4, 28)


def test_weekday_before_near_holiday_keeps_weekday():
    """«ביום ראשון לפני פסח» כשהחג קרוב והיום-בשבוע לפניו ⇒ היום-בשבוע נשאר (502)."""
    d = _d("אשלם ביום ראשון לפני פסח", today="2027-04-12")
    assert d.promise_date == date(2027, 4, 18), (d.promise_date, d.tags)


@pytest.mark.parametrize("t,exp", [("אשלם אחרי פסח, ביום ראשון", True), ("i'll pay after purim, on a monday", True),
                                   ("אשלם ביום ראשון", False), ("אשלם אחרי פסח", False),
                                   ("אשלם אחרי ראש השנה", False), ("i'll pay on sunday", False)])
def test_detector(t, exp):
    assert far_anchor_with_weekday(normalize(t)) is exp
