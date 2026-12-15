"""critic סבב 604 · AAAAAAAAAAAAAA 🟡 (גבי מנוע) — יום-בשבוע דורס עוגן רחוק (חג/שנה) ⇒ תאריך שגוי קרוב.

«אשלם אחרי פסח, ביום ראשון» / «אשלם ביום שני אחרי ל״ג בעומר» / «I'll pay after Purim, on a Monday» / «אשלם בשנה הבאה
ביום שישי» / «אשלם אחרי החגים ביום חמישי» ⇒ promise עם **היום-בשבוע הקרוב** (9.11–15.11), escalate=none. «אחרי פסח» לבדו
⇒ אופק רחוק/כרטיס; התוספת «ביום ראשון» הופכת אותו להבטחה לשבוע הזה. מקצה לקצה (SMS, אומת): תקציר «התחייב/ה לשלם עד
יום ראשון 15.11», טיוטה ללקוחה «רשמנו שהתשלום צפוי עד יום ראשון 15.11» (סותר את מה שאמרה), needs_owner=0, השהיה עד
16.11 — ואז תזכורות חודשים לפני המועד שהלקוחה נקבה. גם ב-AWAITING_DATE («אחרי פורים, ביום ראשון») — ועוקף את
`vague_again` של 812 (חריג `_NEAR_WEEKDAY_812`).
בקרה: «אשלם ביום ראשון» ⇒ 15.11 (נכון); «אחרי פורים» ב-AWAITING_DATE ⇒ vague_again + כרטיס.
"""
from datetime import date

import pytest

from app.conversation import Escalation, respond
from evals.harness import build_ctx


def _d(t, st="idle"):
    return respond(t, build_ctx({"total": 120000, "name": "דנה כהן", "state": st}))


FAR = ["אשלם אחרי פסח, ביום ראשון", "אשלם ביום שני אחרי ל\"ג בעומר", "I'll pay after Purim, on a Monday",
       "אשלם בשנה הבאה ביום שישי", "אשלם אחרי החגים ביום חמישי"]


@pytest.mark.xfail(strict=True, reason="AAAAAAAAAAAAAA: יום-בשבוע דורס עוגן רחוק ⇒ הבטחה לשבוע הזה")
@pytest.mark.parametrize("t", FAR)
def test_weekday_does_not_override_far_anchor(t):
    d = _d(t)
    assert d.promise_date is None or d.promise_date > date(2026, 12, 31), (d.promise_date, d.tags)


@pytest.mark.xfail(strict=True, reason="AAAAAAAAAAAAAA: ב-AWAITING_DATE יום-בשבוע עוקף את vague_again")
def test_awaiting_date_far_holiday_with_weekday_escalates():
    d = _d("אחרי פורים, ביום ראשון", "awaiting_date")
    assert d.escalate != Escalation.NONE, (d.promise_date, d.tags)


@pytest.mark.xfail(strict=True, reason="AAAAAAAAAAAAAA: מקצה לקצה — «רשמנו עד 15.11» ללקוחה שאמרה אחרי פסח")
def test_inbound_after_passover_sunday_not_recorded_this_week(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", FAR[0])
    row = svc.db.one("SELECT paused_reason FROM customers WHERE phone LIKE '%1234567'")
    assert row["paused_reason"] != "promise:until=2026-11-16", (dict(row), out.get("owner_summary"))


def test_controls():
    assert _d("אשלם ביום ראשון").promise_date == date(2026, 11, 15)
    d = _d("אחרי פורים", "awaiting_date")
    assert "vague_again" in d.tags and d.escalate != Escalation.NONE
