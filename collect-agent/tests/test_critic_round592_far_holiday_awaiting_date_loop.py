"""מבקר סבב 592 · OOOOOOOOOOOOO 🟡 (גבי מנוע) — «אחרי פסח» רחוק בתשובה ל«עד מתי?» ⇒ אותה שאלה שוב ושוב, בלי כרטיס.

`holiday_after` פותר «אחרי <חג>» רק כשהחג בתוך `_HOLIDAY_AFTER_HORIZON` (60 יום); רחוק ⇒ None ⇒ `vague_date` ⇒ «עד איזה
תאריך בערך יהיה נוח לכם?» + השהיה 3 ימים, escalate=none. ב-8.11.2026 (פסח 22.4.2027) מקצה לקצה (אומת, SMS):
«אשלם» ⇒ «עד מתי?» ⇒ «אחרי פסח» ⇒ **אותה שאלה** ⇒ «אמרתי כבר, אחרי פסח» ⇒ אותה שאלה ⇒ «אחרי פסח!!» ⇒ אותה שאלה; בכל
התורות needs_owner=0, paused_reason=promise:until=2026-11-11 (3 ימים) — בעל העסק לא שומע על בקשת דחייה של 5 חודשים,
והתזכורות חוזרות אחרי 3 ימים. היפוך: באותו מצב (AWAITING_DATE) תשובה שלא זוהתה כלל — «בעוד שנה», «במרץ» — ⇒ unknown +
escalate=normal (כרטיס). כלומר תשובה **מזוהה** (חג רחוק) מקבלת פחות הגנה מתשובה לא מזוהה. (300/301 תיקנו את הלולאה רק
כשהחג קרוב — שם הוא נפתר לתאריך.)
ביקורת: ב-25.3.2027 «אשלם אחרי פסח» ⇒ 5.5 + over_limit; ב-AWAITING_DATE «בעוד שנה» ⇒ escalate=normal.
רכיב: app/conversation.py → ענף ההבטחה בלי תאריך (`vague` ⇒ שאלה חוזרת) + `holiday_after` (`_HOLIDAY_AFTER_HORIZON`) —
חג רחוק שזוהה ⇒ over_limit/הסלמה (מעבר לתקרה), ולעולם לא אותה שאלה ב-AWAITING_DATE.
"""
from __future__ import annotations

from dataclasses import replace
from datetime import date

import pytest

from app.conversation import Escalation, respond
from evals.harness import build_ctx


def _ask(text, today=None):
    ctx = build_ctx({"total": 120000, "name": "דנה כהן", "state": "awaiting_date"})
    return respond(text, replace(ctx, today=today) if today else ctx)


def test_control_near_pesach_resolves():
    r = _ask("אשלם אחרי פסח", date(2027, 3, 25))
    assert (r.requested_date or r.promise_date) >= date(2027, 4, 22)


def test_control_unrecognized_answer_escalates():
    assert _ask("בעוד שנה").escalate != Escalation.NONE


@pytest.mark.xfail(strict=True, reason="OOOOOOOOOOOOO: חג רחוק ב-AWAITING_DATE ⇒ אותה שאלה, escalate=none")
@pytest.mark.parametrize("text", ["אחרי פסח", "אמרתי כבר, אחרי פסח", "אחרי החגים"])
def test_far_holiday_answer_escalates(text):
    r = _ask(text)
    assert r.escalate != Escalation.NONE, (r.tags, r.escalate, r.pause_until)


@pytest.mark.xfail(strict=True, reason="OOOOOOOOOOOOO: מקצה לקצה — 3 תורות, אותה שאלה, needs_owner=0")
def test_inbound_repeated_far_holiday_reaches_owner(svc):
    svc.sync()
    for t in ["אשלם", "אחרי פסח", "אמרתי כבר, אחרי פסח"]:
        svc.inbound("sms", "050-1234567", t)
    rows = svc.db.q("SELECT needs_owner FROM messages WHERE direction='in' ORDER BY id")
    assert any(r["needs_owner"] for r in rows[1:]), [r["needs_owner"] for r in rows]
