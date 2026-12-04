"""מנהל 610 — מבקר 395 IIIII 🟠: הסדר `approved`/`proposed` עם `installments` פגום דולג בכל סבב (602) ⇒ `_in_live_plan`
אמת לנצח: החשבוניות בלי תזכורות, בלי החמצה/פקיעה ובלי כרטיס — החוב קפוא בשקט. עכשיו: superseded (פעם אחת) + יומן
`plan_corrupt` (where: sweep) + כרטיס «דורש טיפול» `plan_corrupt` + שחרור השהיית ההסדר. תקין ⇒ ביט-זהה."""
from dataclasses import replace
from datetime import timedelta
from pathlib import Path

import pytest

from app.service import plan_corrupt_text
from tests.test_mgr602_corrupt_plans_dispatch import JUNK, _approved_plan

ROOT = Path(__file__).resolve().parents[1]


def _active(svc):
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat())


def _corrupt(svc, pid, junk="{not json"):
    svc.db.x("UPDATE plans SET installments=? WHERE id=?", (junk, pid))


def _cards(svc, pid):
    return svc.db.q("SELECT * FROM messages WHERE intent='plan_corrupt' AND message_id=?", (f"plan_corrupt:{pid}",))


def _audits(svc, pid):
    return [r for r in svc.db.q("SELECT * FROM audit WHERE action='plan_corrupt'") if f'"plan": {pid}' in r["detail"]
            or f'"plan":{pid}' in r["detail"]]


@pytest.mark.parametrize("which", [0, 1], ids=["approved", "proposed"])
@pytest.mark.parametrize("junk", JUNK[:6], ids=lambda j: j[:12])
def test_corrupt_plan_superseded_with_card(svc, which, junk):
    pid = _approved_plan(svc)[which]
    p = svc.db.one("SELECT * FROM plans WHERE id=?", (pid,))
    _corrupt(svc, pid, junk)
    _active(svc)
    assert svc._in_live_plan(p["invoice_id"])
    out = svc._sweep_plans()
    assert out["corrupt"] == [pid]
    assert svc.db.one("SELECT status FROM plans WHERE id=?", (pid,))["status"] == "superseded"
    assert not svc._in_live_plan(p["invoice_id"])
    cards = _cards(svc, pid)
    assert len(cards) == 1 and cards[0]["needs_owner"] == 1 and cards[0]["direction"] == "system"
    assert "נפגמו" in cards[0]["body"]
    # פעם אחת: סבב נוסף לא מוסיף כרטיס/יומן
    assert svc._sweep_plans()["corrupt"] == []
    assert len(_cards(svc, pid)) == 1


def test_reminders_resume_after_corrupt_plan(svc, clock):
    pid = _approved_plan(svc)[0]
    p = svc.db.one("SELECT * FROM plans WHERE id=?", (pid,))
    _corrupt(svc, pid)
    for _ in range(3):
        clock.now += timedelta(days=10)
        _active(svc)
        svc.plan()
    n = svc.db.one("SELECT COUNT(*) n FROM reminders WHERE invoice_id=?", (p["invoice_id"],))["n"]
    assert n >= 1
    # התזכורת לא יוצאת בלי אישור
    assert not svc.db.one("SELECT 1 FROM reminders WHERE invoice_id=? AND status='sent'", (p["invoice_id"],))


def test_audit_once_with_where_sweep(svc):
    pid = _approved_plan(svc)[0]
    _corrupt(svc, pid)
    _active(svc)
    svc._sweep_plans()
    svc._sweep_plans()
    rows = _audits(svc, pid)
    assert len(rows) == 1 and "sweep" in rows[0]["detail"]


@pytest.mark.parametrize("reason,released", [("plan_request", True), ("cant_pay", True), ("disputed", False)])
def test_plan_pause_released_others_kept(svc, reason, released):
    pid = _approved_plan(svc)[0]
    cid = svc.db.one("SELECT customer_id FROM plans WHERE id=?", (pid,))["customer_id"]
    svc.db.x("UPDATE customers SET paused_reason=? WHERE id=?", (reason, cid))
    _corrupt(svc, pid)
    _active(svc)
    svc._sweep_plans()
    now = svc.db.one("SELECT paused_reason FROM customers WHERE id=?", (cid,))["paused_reason"]
    body = _cards(svc, pid)[0]["body"]
    if released:
        assert now is None and "חוזרות לאישורכם" in body
    else:
        assert now == reason and "השהיה נוספת" in body


def test_healthy_plans_untouched(svc):
    pids = _approved_plan(svc)
    _active(svc)
    before = [dict(r) for r in svc.db.q("SELECT * FROM plans ORDER BY id")]
    assert svc._sweep_plans()["corrupt"] == []
    assert [dict(r) for r in svc.db.q("SELECT * FROM plans ORDER BY id")] == before
    assert not svc.db.one("SELECT 1 FROM messages WHERE intent='plan_corrupt'")
    assert pids


@pytest.mark.parametrize("st", ["completed", "missed", "superseded"])
def test_closed_corrupt_plan_not_touched(svc, st):
    pid = _approved_plan(svc)[0]
    svc.db.x("UPDATE plans SET status=? WHERE id=?", (st, pid))
    _corrupt(svc, pid)
    _active(svc)
    assert svc._sweep_plans()["corrupt"] == []
    assert svc.db.one("SELECT status FROM plans WHERE id=?", (pid,))["status"] == st
    assert not _cards(svc, pid)


def test_text_no_contact_details_and_variants():
    a = plan_corrupt_text("דנה", "approved")
    b = plan_corrupt_text(None, "proposed", still_paused=True)
    assert "הסדר התשלומים של דנה" in a and "חוזרות לאישורכם" in a
    assert "הצעת הסדר התשלומים של לקוח" in b and "השהיה נוספת" in b
    assert "@" not in a + b


def test_ui_title_exists():
    src = (ROOT / "web/src/lib/notices.ts").read_text(encoding="utf-8")
    assert "  plan_corrupt: { icon:" in src
