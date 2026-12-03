"""מבקר סבב 390 · EEEEE 🟠: 601 הגן על `offered_plan` במסלול השיחה (`inbox._context`) — לא ב-`app/service.py`.

  - `_clear_plan_offer` (~6471, דרך `_clear_completed_offers` ← `_sweep_plans` ← `plan()`): הסדר שהושלם + שיחה
    ב-awaiting_plan_reply עם offered_plan פגום ⇒ JSONDecodeError ⇒ **התכנון היומי נופל לכולם** (0 תזכורות).
  - `_mark_plan_offered` (~6448, אחרי `_try_send` ב-`approve_plan`): ההצעה **כבר יצאה** והסדר approved — ואז החריגה ⇒
    בעל העסק מקבל שגיאה, `plan_approved` לא נרשם ביומן, וניסיון חוזר ⇒ «כבר הוכרע».
"""
from __future__ import annotations

import pytest

from app.channels import sent_mark, sent_since


def _conv(svc, cid, state):
    svc.inbox   # noqa: B018 — יוצר את טבלת conversations
    svc.db.x("INSERT INTO conversations(customer_id,state,offered_plan,updated_at) VALUES(?,?,?,?) "
             "ON CONFLICT(customer_id) DO UPDATE SET state=excluded.state, offered_plan=excluded.offered_plan",
             (cid, state, "{not json", "2026-12-01T00:00:00"))


@pytest.mark.xfail(strict=True, reason="EEEEE: offered_plan פגום של הסדר שהושלם מפיל את התכנון היומי")
def test_daily_plan_survives_corrupt_offer_on_completed_plan(svc, fake_gi):
    svc.sync()
    pid = svc.propose_plan(1, 3)
    cid = svc.db.one("SELECT customer_id FROM plans WHERE id=?", (pid,))["customer_id"]
    svc.db.x("UPDATE plans SET status='completed' WHERE id=?", (pid,))
    _conv(svc, cid, "awaiting_plan_reply")
    svc.plan()
    assert svc.db.one("SELECT count(*) n FROM reminders")["n"] > 0


@pytest.mark.xfail(strict=True, reason="EEEEE: ההצעה יצאה ואז approve_plan נופל — בלי plan_approved ביומן")
def test_plan_approval_after_send_survives_corrupt_offer(svc, fake_gi):
    svc.sync()
    pid = svc.propose_plan(1, 3)
    cid = svc.db.one("SELECT customer_id FROM plans WHERE id=?", (pid,))["customer_id"]
    _conv(svc, cid, "idle")
    m = sent_mark(svc.sender.sent)
    try:
        svc.approve_plan(pid)
    finally:
        assert len(sent_since(svc.sender.sent, m)) == 1
    assert svc.db.one("SELECT count(*) n FROM audit WHERE action='plan_approved'")["n"] == 1
