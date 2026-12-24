"""critic סבב 597 · TTTTTTTTTTTTT 🟡 (גבי מנוע) — תקיפת 1528ad6f (NNNNNNNNNNNNN): אופק ארוך בניסוח לא-מספרי עוקף.

התיקון מפענח «בעוד 3 חודשים / חצי שנה / שנה / שנתיים», «in 3 months / a year and a half» ⇒ promise_over_limit + כרטיס.
אבל «אשלם בשנה הבאה», «אשלם רק בשנה הבאה», «אשלם עוד שנה» (בלי «בעוד»), «אשלם בעוד כמה חודשים», «אשלם בעוד רבעון»,
«I'll pay next year» ⇒ promise בלי תאריך, escalate=none. מקצה לקצה (SMS, אומת): needs_owner=0, השהיה רכה
promise:until=11.11, תקציר «אמר/ה שישלם/תשלם (בלי תאריך). שאלתי עד מתי» — בקשת דחייה של חודשים/שנה לא מגיעה לבעל העסק.
בקרה: «אשלם בעוד שנה» ⇒ promise_over_limit + needs_owner=1; «I'll pay in a few months» ⇒ plan_request.

נסגר (גבי backend 24.12, הוראת Grok): (א) מה שיש לו אורך — «עוד שנה» / «עוד חצי שנה» / «עוד שנתיים» (בלי «ב») ו«(ב)עוד
רבעון» — מפוענח לתאריך ⇒ promise_over_limit כמו «בעוד שנה». (ב) מה שאין לו תאריך — «בשנה הבאה», «בעוד כמה חודשים»,
«ברבעון הבא», «next year», «in the coming months» — לא ממציאים תאריך: התג `far_horizon` + כרטיס לבעל העסק, השאלה
«עד מתי?» נשארת. נבדק רק כשלא פוענח תאריך («ב-5.1 בשנה הבאה» ⇒ התאריך), ולא נוגע במועד קרוב («עוד השנה», «מחר»).
"""
import pytest

from app.conversation import Escalation, Intent, respond
from evals.harness import build_ctx


def _d(t):
    return respond(t, build_ctx({"total": 120000, "name": "דנה כהן"}))


FAR = ["אשלם בשנה הבאה", "אשלם רק בשנה הבאה", "אשלם עוד שנה", "אשלם בעוד כמה חודשים", "אשלם בעוד רבעון",
       "I'll pay next year"]


@pytest.mark.parametrize("t", FAR)
def test_far_vague_horizon_escalates(t):
    d = _d(t)
    assert d.escalate != Escalation.NONE, (d.intent, d.escalate, d.promise_date, d.tags)


def test_inbound_next_year_reaches_owner(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "אשלם בשנה הבאה")
    row = svc.db.one("SELECT needs_owner FROM messages WHERE direction='in'")
    assert row["needs_owner"] == 1, (dict(row), out["intent"], out.get("owner_summary"))


MORE_FAR = ["אשלם ברבעון הבא", "אשלם בחודשים הקרובים", "אשלם בעוד מספר חודשים", "אשלם רק בשנה שאחרי",
            "אשלם בעוד כמה שנים", "I'll pay sometime next year", "I'll pay in the coming months",
            "I will pay next quarter", "אשלם עוד שנתיים", "אשלם עוד חצי שנה"]


@pytest.mark.parametrize("t", MORE_FAR)
def test_more_far_variants_escalate(t):
    d = _d(t)
    assert d.intent == Intent.PROMISE and d.escalate != Escalation.NONE, (d.intent, d.escalate, d.tags)
    assert "far_horizon" in d.tags or "promise_over_limit" in d.tags, d.tags


def test_vague_far_horizon_invents_no_date_and_keeps_question():
    d = _d("אשלם בשנה הבאה")
    assert "far_horizon" in d.tags and d.promise_date is None and d.requested_date is None
    assert d.reply and "תאריך" in d.reply and not d.auto_send
    assert "רחוק" in d.owner_summary and "אשלמ" not in d.owner_summary   # בלי ציטוט מנורמל (אותיות סופיות)


def test_length_without_bet_is_parsed_like_with_it():
    assert _d("אשלם עוד שנה").requested_date == _d("אשלם בעוד שנה").requested_date
    assert "promise_over_limit" in _d("אשלם בעוד רבעון").tags


@pytest.mark.parametrize("t", ["אשלם עוד השנה", "אשלם מחר", "אשלם בשבוע הבא", "אשלם בחודש הבא", "I'll pay next week",
                               "אשלם ב-5.1 בשנה הבאה"])
def test_near_or_dated_is_not_far_horizon(t):
    assert "far_horizon" not in _d(t).tags


def test_existing_promise_kept_but_owner_sees_far_request():
    """כבר יש מועד מוסכם (מנהל 549) — ההבטחה נשמרת, אבל בקשת הדחייה הרחוקה מגיעה לבעל העסק."""
    from dataclasses import replace
    from datetime import date

    from app.conversation import State
    ctx = replace(build_ctx({"total": 120000, "name": "דנה כהן"}), state=State.PROMISED,
                  promised_until=date(2026, 11, 20))
    d = respond("אשלם בשנה הבאה", ctx)
    assert {"promise_kept", "far_horizon"} <= set(d.tags) and d.escalate != Escalation.NONE, (d.tags, d.escalate)
    assert d.promise_date == date(2026, 11, 19)
    plain = respond("אשלם, אל דאגה", ctx)
    assert "far_horizon" not in plain.tags


def test_controls():
    d = _d("אשלם בעוד שנה")
    assert d.intent == Intent.PROMISE and "promise_over_limit" in d.tags and d.escalate != Escalation.NONE
    assert _d("I'll pay in a few months").intent == Intent.PLAN_REQUEST
