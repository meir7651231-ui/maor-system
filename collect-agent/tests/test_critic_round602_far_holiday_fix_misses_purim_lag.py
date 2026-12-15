"""critic סבב 602 · YYYYYYYYYYYYY 🟡 (גבי מנוע) — תקיפת 0c1e72ae (OOOOOOOOOOOOO): חג רחוק לא מוכר עדיין בלולאה.

התיקון: ב-AWAITING_DATE, `holiday_after(t, today, horizon=400)` מזהה חג רחוק ⇒ far_holiday + כרטיס. אבל רק לחגים
שהמפענח מכיר: «אחרי פסח» / «אחרי שבועות» / «אחרי החגים» / «after Passover» ⇒ כרטיס. «אחרי פורים» (~4 חודשים),
«אחרי ל״ג בעומר» (~6 חודשים), «אחרי ט״ו בשבט» (~3 חודשים), «בפסח» ⇒ vague_date, escalate=none — בדיוק הלולאה של 592.
מקצה לקצה (SMS, אומת, 3 תורות אחרי «אשלם»): כל תשובה ⇒ promise/none, אותה טיוטה «עד איזה תאריך בערך יהיה נוח לכם?»,
השהיה רכה promise:until=11.11 — בקשת דחייה של חודשים לא מגיעה לבעל העסק.
בקרה: «אחרי פסח» ב-AWAITING_DATE ⇒ far_holiday + escalate≠none.
"""
import pytest

from app.conversation import Escalation, respond
from evals.harness import build_ctx


def _d(t):
    return respond(t, build_ctx({"total": 120000, "name": "דנה כהן", "state": "awaiting_date"}))


FAR = ["אחרי פורים", "אחרי ל\"ג בעומר", "אחרי ט\"ו בשבט", "בפסח"]


@pytest.mark.xfail(strict=True, reason="YYYYYYYYYYYYY: חג רחוק שלא ב-holiday_after ⇒ vague_date בלי כרטיס")
@pytest.mark.parametrize("t", FAR)
def test_far_holiday_answer_escalates(t):
    d = _d(t)
    assert d.escalate != Escalation.NONE, (d.intent, d.escalate, d.tags)


@pytest.mark.xfail(strict=True, reason="YYYYYYYYYYYYY: מקצה לקצה — 3 תורות «אחרי פורים» בלי כרטיס")
def test_inbound_purim_loop_reaches_owner(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "אשלם")
    for _ in range(3):
        svc.inbound("sms", "050-1234567", "אחרי פורים")
    rows = svc.db.q("SELECT needs_owner FROM messages WHERE direction='in' ORDER BY id")
    assert any(r["needs_owner"] for r in rows[1:]), [r["needs_owner"] for r in rows]


def test_control_passover_escalates():
    d = _d("אחרי פסח")
    assert "far_holiday" in d.tags and d.escalate != Escalation.NONE
