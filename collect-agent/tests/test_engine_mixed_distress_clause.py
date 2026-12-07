"""גבי מנוע · BACKLOG (מנהל 671 «הבא» 2): הודעה מעורבת — פסוקית מגינה + פסוקית רגילה. «אני במצוקה, אשלם בשבוע הבא»
זוהתה כ-promise בלבד ⇒ בלי השהיה ובלי דחוף, והתזכורות ממשיכות ללקוחה שכתבה שהיא במצוקה. הכרעת מנוע (צרה): «אני
במצוקה» כפסוקית שלמה (הצהרה עצמית) ⇒ מצוקה גם בהודעה מעורבת, וההבטחה נשמרת משנית — בעל העסק מחליט. לא נגענו ב-
WRONG_PERSON/OPT_OUT (עצירה לצמיתות), לא ב«מצוקה כלכלית» (⇒ cant_pay) ולא ב«הצילו, עוד תזכורת?» (רוגז, לא מצוקה)."""
from __future__ import annotations

from dataclasses import replace
from datetime import timedelta

import pytest

from app.conversation import detect


def _iv(t):
    return [i.value for i in detect(t)]


@pytest.mark.parametrize("text", [
    "אני במצוקה, אשלם בשבוע הבא", "אני במצוקה. אשלם בשבוע הבא", "שלום, אני במצוקה, אשלם כשאוכל",
    "אני ממש במצוקה, תנו לי זמן", "אשלם מחר, אני במצוקה", "אני במצוקה קשה, אין לי כסף",
])
def test_distress_clause_in_mixed_message(text):
    assert "distress" in _iv(text)


@pytest.mark.parametrize("text", ["אני במצוקה, אשלם בשבוע הבא", "אשלם מחר, אני במצוקה"])
def test_promise_kept_as_secondary(text):
    assert "promise" in _iv(text)


@pytest.mark.parametrize("text", [
    "הצילו, עוד תזכורת?",                       # רוגז — נשאר הודעה-שלמה בלבד (מנהל 289)
    "אני במצוקה כלכלית, אשלם בשבוע הבא",       # ⇒ cant_pay
    "מי אמר אני במצוקה? אשלם מחר",              # לא הצהרה עצמית
    "אני לא במצוקה, אשלם מחר",
])
def test_no_false_distress(text):
    assert "distress" not in _iv(text)


def test_mixed_message_pauses_and_escalates(svc):
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat())
    svc.sync()
    res = svc.inbound("sms", "050-1234567", "אני במצוקה, אשלם בשבוע הבא")
    assert res["intent"] == "distress" and res["escalation"] == "urgent"
    c = svc.db.one("SELECT paused_reason FROM customers WHERE id=1")
    assert (c["paused_reason"] or "").startswith("distress")


def test_mgr672_hard_then_distress():
    # BACKLOG מנהל 672: «קשה לי. אני במצוקה» ⇒ היה cant_pay בלי דחוף
    assert "distress" in _iv("קשה לי. אני במצוקה")
