"""מבקר סבב 591 · NNNNNNNNNNNNN 🟡 (גבי מנוע) — הבטחה רחוקה יותר ⇒ פחות הגנה: «בעוד 3 חודשים / חצי שנה / שנה» לא מפוענח.

«אשלם בעוד חודשיים» ⇒ תאריך מפוענח (7.1) ⇒ `promise_over_limit` ⇒ escalate=normal, needs_owner=1,
השהיה עד 23.11 (התקרה).
אבל אופק ארוך יותר — «אשלם בעוד 3 חודשים», «בעוד חצי שנה», «בעוד שנה», «בעוד שנתיים», «בעוד 400 ימים», «I'll pay in
two years» — לא מפוענח ⇒ ברירת-מחדל: השהיה רכה **3 ימים** (promise:until=2026-11-11), escalate=none, בלי תגית,
needs_owner=0 (אומת מקצה לקצה), וטיוטה ששואלת את הלקוח «עד איזה תאריך בערך יהיה נוח» — שאלה שכבר נענתה. אחרי 3 ימים
התזכורות חוזרות ללקוחה שאמרה «בעוד שנה», ובעל העסק לא שמע על בקשת דחייה ארוכה מהתקרה (בדיוק מה ש-over_limit נועד לו).
ביקורת: «בעוד שבועיים» ⇒ תאריך + בלי הסלמה (בתוך התקרה); «בעוד חודשיים» / «1/1/2030» ⇒ over_limit.
רכיב: app/conversation.py → פענוח מועד ההבטחה (יחידות «חודשים» עם מספר > 2 / «חצי שנה» / «שנה/שנתיים» / «N ימים»
גדול) — לפחות: אופק יחסי שזוהה אך לא חושב ⇒ promise_over_limit (הסלמה), לא שאלת-הבהרה בהשהיה של 3 ימים.
"""
from __future__ import annotations

import pytest

from app.conversation import Escalation, respond
from evals.harness import build_ctx

_LONG = ["אשלם בעוד 3 חודשים", "אשלם בעוד חצי שנה", "אשלם בעוד שנה", "אשלם בעוד שנתיים", "אשלם בעוד 400 ימים",
         "I'll pay in two years"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def test_control_two_months_over_limit_escalates():
    d = _d("אשלם בעוד חודשיים")
    assert "promise_over_limit" in d.tags and d.escalate != Escalation.NONE


def test_control_two_weeks_within_limit():
    d = _d("אשלם בעוד שבועיים")
    assert "promise_over_limit" not in d.tags and str(d.pause_until) == "2026-11-23"


@pytest.mark.xfail(strict=True, reason="NNNNNNNNNNNNN: אופק ארוך מהתקרה לא מפוענח ⇒ 3 ימים בלי הסלמה")
@pytest.mark.parametrize("text", _LONG)
def test_long_horizon_escalates_like_two_months(text):
    d = _d(text)
    assert "promise_over_limit" in d.tags and d.escalate != Escalation.NONE, (d.tags, d.escalate, d.pause_until)


def test_control_inbound_two_months_card(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "אשלם בעוד חודשיים")
    assert svc.db.one("SELECT needs_owner FROM messages WHERE direction='in'")["needs_owner"] == 1


@pytest.mark.xfail(strict=True, reason="NNNNNNNNNNNNN: «בעוד שנה» ⇒ needs_owner=0 + השהיה 3 ימים")
def test_inbound_one_year_reaches_owner(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "אשלם בעוד שנה")
    assert svc.db.one("SELECT needs_owner FROM messages WHERE direction='in'")["needs_owner"] == 1
