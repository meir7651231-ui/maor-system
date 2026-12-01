"""מנהל 552 (ℹ️ 550): הסדר `approved` שכל תשלומיו התקבלו מסומן «הושלם» כבר בסנכרון/בקובץ — לא רק בריצת התכנון.

היה: הקובץ/הסנכרון סגר את התשלום האחרון ⇒ `plan_progress` כבר 3/3, אבל `status` נשאר `approved` עד `POST /plan`
של הבוקר (`_sweep_plans`) ⇒ בעל העסק ראה «מאושר 3/3». עכשיו `_complete_missed_plans` (רץ מ-`_resolve_plan_cards`
בסוף sync / import_csv / סימון ידני) מכסה גם `approved`.
שמירה על 399/235: ההצעה בשיחה נשארת עד ריצת התכנון ⇒ «מאשר» מאותו יום = כרטיס האמת («סומנה כשולמה»), בלי טיוטה.
אחרי ריצת התכנון ההצעה יורדת (204) ⇒ «מאשר» כבר לא plan_accept.
"""
import json

from tests.test_critic_round235_plan_accept_after_csv_change import DANA, H, _plan_sent

PAID = H + f"9001,דנה כהן,{DANA},d@x.example,1200,שולם,01/10/26,15/10/26\n"


def _audits(svc, action):
    return [json.loads(r["detail"]) for r in svc.db.q("SELECT detail FROM audit WHERE action=? ORDER BY id", (action,))]


def test_completed_immediately_on_file(svc, clock):
    _plan_sent(svc, clock)
    svc.import_csv(PAID.encode())
    assert svc.db.one("SELECT status FROM plans")["status"] == "completed"
    assert _audits(svc, "plan_completed") == [{"plan": 1, "at_sync": True}]
    # ההצעה בשיחה עוד לא נוקתה (עד ריצת התכנון)
    assert svc.db.one("SELECT offered_plan FROM conversations")["offered_plan"]


def test_daily_run_clears_offer_without_double_audit(svc, clock):
    _plan_sent(svc, clock)
    svc.import_csv(PAID.encode())
    svc.plan()
    assert svc.db.one("SELECT status FROM plans")["status"] == "completed"
    assert len(_audits(svc, "plan_completed")) == 1
    assert _audits(svc, "plan_offer_cleared")
    c = svc.db.one("SELECT state, offered_plan FROM conversations")
    assert c["state"] == "idle" and c["offered_plan"] is None
    r = svc.inbound("sms", DANA, "מאשר")
    assert r["intent"] != "plan_accept"   # מבקר 204 — אין הסדר לאשר


def test_same_day_accept_gets_truthful_card(svc, clock):
    _plan_sent(svc, clock)
    svc.import_csv(PAID.encode())
    r = svc.inbound("sms", DANA, "מאשר")
    assert r["intent"] == "plan_accept" and "plan_accept_closed" in r["tags"]
    assert "סומנה כשולמה" in r["owner_summary"]
    assert not svc.db.q("SELECT 1 FROM drafts WHERE intent='plan_accept' AND status IN ('pending_approval','approved')")


def test_partial_payment_stays_approved(svc, clock):
    _plan_sent(svc, clock)
    svc.import_csv((H + f"9001,דנה כהן,{DANA},d@x.example,800,פתוח,01/10/26,15/10/26\n").encode())
    assert svc.db.one("SELECT status FROM plans")["status"] == "approved"
    assert not _audits(svc, "plan_completed")


def test_completed_with_raised_open_invoice_holds_accept(svc, clock):
    """הושלם כי היתרה הפתוחה ≤ התוספת שנרשמה (203), אבל החשבונית עוד פתוחה ⇒ «מאשר» לא מקבל טיוטת «תשלום ראשון»."""
    _plan_sent(svc, clock)
    svc.db.x("UPDATE plans SET raised_agorot=50000")
    svc.import_csv((H + f"9001,דנה כהן,{DANA},d@x.example,500,פתוח,01/10/26,15/10/26\n").encode())
    assert svc.db.one("SELECT status FROM plans")["status"] == "completed"
    r = svc.inbound("sms", DANA, "מאשר")
    assert r["intent"] == "plan_accept" and "plan_accept_completed" in r["tags"]
    assert "הושלם" in r["owner_summary"] and "9001" in " ".join(r.get("owner_actions") or [])
    assert not svc.db.q("SELECT 1 FROM drafts WHERE intent='plan_accept' AND status IN ('pending_approval','approved')")
    assert _audits(svc, "plan_accept_held_completed") == [{"plan": 1}]


def test_completion_releases_plan_pause_at_sync(svc, clock):
    _plan_sent(svc, clock)
    svc.db.x("UPDATE customers SET paused_reason='plan_request'")
    svc.import_csv(PAID.encode())
    assert svc.db.one("SELECT paused_reason FROM customers")["paused_reason"] is None
