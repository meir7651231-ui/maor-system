"""מנהל 627 (STATUS 625/626 «הבא» 2 — מבנה: `_recover_stuck_plans`).

באג (🟡, שרת): הסדר שנשאר `approving` (התהליך נהרג באמצע אישור) משוחזר לפי «האם קיימת טיוטת plan_offer להסדר».
הבדיקה לא סיננה סטטוס ⇒ טיוטה **ישנה שלא יצאה** (ניסיון קודם שנכשל בשליחה ⇒ `rejected`; הצעה שהתיישנה ⇒ `rejected`;
אישור שאיבד את התפיסה ⇒ `superseded`) נחשבה «כבר נוצרה טיוטת ההצעה» ⇒ ההסדר סומן `approved` — הסדר «פעיל» שהלקוח
מעולם לא קיבל: התזכורות מוחזקות על לוח שלא נשלח, ו«מאשר» של הלקוח לא קשור לשום הצעה.
תיקון: רק טיוטה **חיה או שיצאה** (approved/sending/sent_dry_run/sent/send_unknown) = נקודת האל-חזור ⇒ approved;
אחרת ⇒ proposed (בעל העסק מאשר שוב).
"""
from __future__ import annotations

import inspect

import pytest

from app import service as service_mod


def _stuck_plan(svc):
    svc.sync()
    inv = svc.db.one("SELECT id, customer_id FROM invoices WHERE status='open' ORDER BY id LIMIT 1")
    pid = svc.db.x("INSERT INTO plans(customer_id,invoice_id,installments,status,created_at) "
                   "VALUES(?,?,'[]','approving','2026-11-08T10:00:00')", (inv["customer_id"], inv["id"]))
    return pid, inv


def _offer(svc, pid, inv, status):
    svc.inbox  # noqa: B018 — מוודא שטבלת הטיוטות קיימת
    svc.db.x("INSERT INTO drafts(customer_id,channel,to_addr,body,intent,status,escalate,owner_summary,"
             "owner_actions,plan_id,created_at) VALUES(?,'sms','0501234567','הצעה','plan_offer',?,'none',"
             "'', '[]', ?, '2026-11-08T10:00:00')", (inv["customer_id"], status, pid))


def _recover(svc):
    svc._recover_stuck_plans(svc.clock() + svc.CLAIM_STALE * 2)


@pytest.mark.parametrize("dead", ["rejected", "superseded", "pending_approval"])
def test_dead_offer_draft_does_not_approve_plan(svc, dead):
    pid, inv = _stuck_plan(svc)
    _offer(svc, pid, inv, dead)
    _recover(svc)
    assert svc.db.one("SELECT status FROM plans WHERE id=?", (pid,))["status"] == "proposed"


@pytest.mark.parametrize("live", ["approved", "sending", "sent_dry_run", "send_unknown"])
def test_live_or_sent_offer_draft_approves_plan(svc, live):
    pid, inv = _stuck_plan(svc)
    _offer(svc, pid, inv, "rejected")      # ניסיון ישן שנכשל — לא משנה
    _offer(svc, pid, inv, live)
    _recover(svc)
    assert svc.db.one("SELECT status FROM plans WHERE id=?", (pid,))["status"] == "approved"


def test_no_draft_returns_to_proposed(svc):
    pid, _ = _stuck_plan(svc)
    _recover(svc)
    assert svc.db.one("SELECT status FROM plans WHERE id=?", (pid,))["status"] == "proposed"
    assert svc.db.one("SELECT 1 FROM audit WHERE action='plan_approving_recovered'")


def test_source_guard_offer_status_filtered():
    src = inspect.getsource(service_mod.CollectService._recover_stuck_plans)
    assert "intent='plan_offer' AND status IN" in src


# ── `_withdraw_stale_claimed`: מעבר ההסדר נבדק (STATUS 625 «הבא» 2) ──────────────────────────────────────────────
PHONE = "050-1234567"


def _queued_offer(svc):
    from dataclasses import replace
    from datetime import timedelta
    svc.sync()
    cid = svc.db.one("SELECT id FROM customers WHERE phone=?", (PHONE,))["id"]
    pid = svc.propose_plan(cid, 3)
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=30)).isoformat())
    assert svc.approve_plan(pid)["queued"] is True
    dr = svc.db.one("SELECT * FROM drafts WHERE plan_id=? AND status='approved'", (pid,))
    return cid, pid, dr


def _stale_cards(svc, cid):
    return svc.db.q("SELECT 1 FROM messages WHERE customer_id=? AND intent='stale_draft'", (cid,))


def test_stale_withdraw_skips_card_when_plan_claimed_elsewhere(svc):
    """/plans תפס את ההסדר (approving) — ההצעה יוצאת משם ⇒ בלי «לא נשלחה… שלחו הצעה חדשה» ובלי דחיית ההסדר."""
    cid, pid, dr = _queued_offer(svc)
    svc.db.x("UPDATE plans SET status='approving' WHERE id=?", (pid,))
    assert svc.inbox._withdraw_stale_claimed(dr) is True
    assert svc.db.one("SELECT status FROM plans WHERE id=?", (pid,))["status"] == "approving"
    assert svc.db.one("SELECT status FROM drafts WHERE id=?", (dr["id"],))["status"] == "rejected"
    assert not _stale_cards(svc, cid)
    a = svc.db.one("SELECT detail FROM audit WHERE action='draft_stale' ORDER BY id DESC LIMIT 1")
    assert '"plan_status": "approving"' in a["detail"]


def test_stale_withdraw_normal_rejects_plan_and_cards(svc):
    cid, pid, dr = _queued_offer(svc)
    assert svc.inbox._withdraw_stale_claimed(dr) is True
    assert svc.db.one("SELECT status FROM plans WHERE id=?", (pid,))["status"] == "rejected"
    assert len(_stale_cards(svc, cid)) == 1


def test_source_guard_withdraw_plan_update_checked():
    from app import inbox as inbox_mod
    src = inspect.getsource(inbox_mod.ConversationInbox._withdraw_stale_claimed)
    assert "self.db.x(\"UPDATE plans" not in src
    assert "UPDATE plans SET status='rejected'" in src and ")) != 1:" in src
