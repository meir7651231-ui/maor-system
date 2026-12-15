"""critic סבב 597 · TTTTTTTTTTTTT 🟡 (גבי מנוע) — תקיפת 1528ad6f (NNNNNNNNNNNNN): אופק ארוך בניסוח לא-מספרי עוקף.

התיקון מפענח «בעוד 3 חודשים / חצי שנה / שנה / שנתיים», «in 3 months / a year and a half» ⇒ promise_over_limit + כרטיס.
אבל «אשלם בשנה הבאה», «אשלם רק בשנה הבאה», «אשלם עוד שנה» (בלי «בעוד»), «אשלם בעוד כמה חודשים», «אשלם בעוד רבעון»,
«I'll pay next year» ⇒ promise בלי תאריך, escalate=none. מקצה לקצה (SMS, אומת): needs_owner=0, השהיה רכה
promise:until=11.11, תקציר «אמר/ה שישלם/תשלם (בלי תאריך). שאלתי עד מתי» — בקשת דחייה של חודשים/שנה לא מגיעה לבעל העסק.
בקרה: «אשלם בעוד שנה» ⇒ promise_over_limit + needs_owner=1; «I'll pay in a few months» ⇒ plan_request.
"""
import pytest

from app.conversation import Escalation, Intent, respond
from evals.harness import build_ctx


def _d(t):
    return respond(t, build_ctx({"total": 120000, "name": "דנה כהן"}))


FAR = ["אשלם בשנה הבאה", "אשלם רק בשנה הבאה", "אשלם עוד שנה", "אשלם בעוד כמה חודשים", "אשלם בעוד רבעון",
       "I'll pay next year"]


@pytest.mark.xfail(strict=True, reason="TTTTTTTTTTTTT: אופק ארוך לא-מספרי ⇒ promise בלי תאריך, בלי בעל העסק")
@pytest.mark.parametrize("t", FAR)
def test_far_vague_horizon_escalates(t):
    d = _d(t)
    assert d.escalate != Escalation.NONE, (d.intent, d.escalate, d.promise_date, d.tags)


@pytest.mark.xfail(strict=True, reason="TTTTTTTTTTTTT: מקצה לקצה — needs_owner=0, השהיה רכה 3 ימים")
def test_inbound_next_year_reaches_owner(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "אשלם בשנה הבאה")
    row = svc.db.one("SELECT needs_owner FROM messages WHERE direction='in'")
    assert row["needs_owner"] == 1, (dict(row), out["intent"], out.get("owner_summary"))


def test_controls():
    d = _d("אשלם בעוד שנה")
    assert d.intent == Intent.PROMISE and "promise_over_limit" in d.tags and d.escalate != Escalation.NONE
    assert _d("I'll pay in a few months").intent == Intent.PLAN_REQUEST
