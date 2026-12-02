"""מנהל 571 (תקיפה עצמית של 570): «שולם» ידני בטעות על חשבונית של הסדר מאושר ⇒ ריצת התכנון סימנה את ההסדר «הושלם»
ושחררה את השהיית ההסדר. ביטול הסימון (570) פתח רק את החשבונית ⇒ ההסדר נשאר «הושלם», בלי השהיה, והתכנון הבא הכין
**תזכורת גבייה רגילה** ללקוח שעומד בהסדר. עכשיו ההסדר חוזר למצבו הקודם וההשהיה חוזרת."""
import json
from datetime import timedelta

from tests.test_critic_round235_plan_accept_after_csv_change import DANA, H, _plan_sent


def _mark_and_plan(svc, clock):
    _plan_sent(svc, clock)
    iid = svc.db.one("SELECT id FROM invoices")["id"]
    svc.mark_paid_outside(iid, "owner")
    clock.now += timedelta(hours=1)
    svc.plan()
    assert svc.db.one("SELECT status FROM plans")["status"] == "completed"
    assert svc.db.one("SELECT paused_reason FROM customers")["paused_reason"] is None
    return iid


def _audits(svc, action):
    return [json.loads(r["detail"]) for r in svc.db.q("SELECT detail FROM audit WHERE action=? ORDER BY id", (action,))]


def test_unmark_restores_approved_plan_and_pause(svc, clock):
    iid = _mark_and_plan(svc, clock)
    svc.reopen_invoice(iid, "owner")
    assert svc.db.one("SELECT status FROM plans")["status"] == "approved"
    assert svc.db.one("SELECT paused_reason FROM customers")["paused_reason"] == "plan_request"
    assert _audits(svc, "plan_reopened_after_unmark") == [
        {"plan": 1, "invoice": iid, "status": "approved", "pause": "plan_request"}]
    clock.now += timedelta(hours=1)
    assert svc.plan() == []   # אין תזכורת גבייה רגילה ללקוח שבהסדר
    assert not svc.db.q("SELECT 1 FROM reminders WHERE status='pending_approval'")


def test_unmark_before_plan_run_leaves_plan_alone(svc, clock):
    _plan_sent(svc, clock)
    iid = svc.db.one("SELECT id FROM invoices")["id"]
    svc.mark_paid_outside(iid, "owner")
    svc.reopen_invoice(iid, "owner")
    assert svc.db.one("SELECT status FROM plans")["status"] == "approved"
    assert not _audits(svc, "plan_reopened_after_unmark")
    assert svc.plan() == []


def test_plan_completed_before_mark_not_touched(svc, clock):
    """הסדר שהושלם לפני הסימון (לא בגללו) — לא חוזר."""
    _plan_sent(svc, clock)
    iid = svc.db.one("SELECT id FROM invoices")["id"]
    svc.db.x("UPDATE plans SET status='completed'")
    svc.audit("system", "plan_completed", {"plan": 1})
    clock.now += timedelta(hours=1)
    svc.mark_paid_outside(iid, "owner")
    svc.reopen_invoice(iid, "owner")
    assert svc.db.one("SELECT status FROM plans")["status"] == "completed"
    assert not _audits(svc, "plan_reopened_after_unmark")


def test_other_pause_not_overwritten(svc, clock):
    iid = _mark_and_plan(svc, clock)
    svc.db.x("UPDATE customers SET paused_reason='dispute'")
    svc.reopen_invoice(iid, "owner")
    assert svc.db.one("SELECT status FROM plans")["status"] == "approved"
    assert svc.db.one("SELECT paused_reason FROM customers")["paused_reason"] == "dispute"
    assert "pause" not in _audits(svc, "plan_reopened_after_unmark")[0]


def test_missed_plan_returns_to_missed(svc, clock):
    _plan_sent(svc, clock)
    iid = svc.db.one("SELECT id FROM invoices")["id"]
    svc.db.x("UPDATE plans SET status='missed'")
    svc.mark_paid_outside(iid, "owner")
    clock.now += timedelta(hours=1)
    svc.plan()
    assert svc.db.one("SELECT status FROM plans")["status"] == "completed"
    svc.reopen_invoice(iid, "owner")
    assert svc.db.one("SELECT status FROM plans")["status"] == "missed"


def test_source_paid_after_unmark_completes_again(svc, clock):
    iid = _mark_and_plan(svc, clock)
    svc.reopen_invoice(iid, "owner")
    clock.now += timedelta(hours=1)
    svc.import_csv((H + f"9001,דנה כהן,{DANA},d@x.example,1200,שולם,01/10/26,15/10/26\n").encode())
    assert svc.db.one("SELECT status FROM plans")["status"] == "completed"
