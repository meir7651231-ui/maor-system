"""מנהל 628 (מבקר 408 · AAAAAA 🔴 + BBBBBB 🟡): נתיב ההסדר תחת סימון ר-6.

AAAAAA: הגנות 621–626 ישבו ב-`inbox.approve_draft`; הצעת פריסה נשלחה מ-/plans (`approve_plan`) לקטין/ה, למשפחת
נפטר/ת, למי שבהליך — «3 תשלומים של 400 ₪». עכשיו `propose_plan`/`approve_plan` (וגם אחרי התפיסה — מרוץ) דוחים
בעברית + `plan_refused_owner_hold`; ההצעה נשארת `proposed`; /plans מחזיר `owner_hold` (חי) והכפתור ב-/app כבוי.
BBBBBB: כרטיס «הוחמץ»/«פגום» ללקוח מסומן אמר «אפשר גם להציע הסדר חדש» ולא הזכיר את הסימון.
"""
from __future__ import annotations

from dataclasses import replace
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.service import plan_corrupt_text, plan_missed_text
from tests.conftest import AUTH, OWNER_TOKEN


@pytest.fixture
def api(svc):
    return TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)


def _trial(svc):
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat())


def _offers(svc, cid=1):
    return svc.db.q("SELECT id FROM drafts WHERE customer_id=? AND intent='plan_offer'", (cid,))


@pytest.mark.parametrize("hold", ["minor", "deceased", "insolvency"])
def test_approve_existing_proposal_refused_after_hold(svc, hold):
    svc.sync()
    _trial(svc)
    assert svc.inbox is not None
    pid = svc.propose_plan(1, 3)
    svc.set_hold(1, hold)
    with pytest.raises(ValueError, match="מסומן"):
        svc.approve_plan(pid)
    assert svc.db.one("SELECT status FROM plans WHERE id=?", (pid,))["status"] == "proposed"
    assert not _offers(svc)
    assert svc.db.one("SELECT 1 FROM audit WHERE action='plan_refused_owner_hold'")


def test_propose_refused_under_hold(svc):
    svc.sync()
    svc.set_hold(1, "minor")
    with pytest.raises(ValueError, match="קטין"):
        svc.propose_plan(1, 3)
    assert not svc.db.q("SELECT id FROM plans WHERE customer_id=1")


def test_hold_set_during_claim_refused_and_reverted(svc, monkeypatch):
    """הסימון נקבע בין הבדיקה לתפיסה ⇒ `_approve_plan_claimed` דוחה וה-finally מחזיר ל-proposed."""
    svc.sync()
    _trial(svc)
    assert svc.inbox is not None
    pid = svc.propose_plan(1, 3)
    orig = svc._approve_plan_claimed

    def racing(plan_id, actor):
        svc.db.x("UPDATE customers SET paused_reason='minor' WHERE id=1")
        return orig(plan_id, actor)
    monkeypatch.setattr(svc, "_approve_plan_claimed", racing)
    with pytest.raises(ValueError, match="מסומן"):
        svc.approve_plan(pid)
    assert svc.db.one("SELECT status FROM plans WHERE id=?", (pid,))["status"] == "proposed"
    assert not _offers(svc)


def test_resume_allows_approval_again(svc):
    svc.sync()
    _trial(svc)
    assert svc.inbox is not None
    pid = svc.propose_plan(1, 3)
    svc.set_hold(1, "minor")
    with pytest.raises(ValueError):
        svc.approve_plan(pid)
    svc.resume_customer(1)
    assert svc.approve_plan(pid)["plan_id"] == pid


def test_plans_api_exposes_owner_hold(api, svc):
    svc.sync()
    pid = svc.propose_plan(1, 3)
    svc.set_hold(1, "deceased")
    row = next(p for p in api.get("/plans").json() if p["id"] == pid)
    assert row["owner_hold"] == "נפטר/ה"
    r = api.post(f"/plans/{pid}/approve")
    assert r.status_code >= 400 and "מסומן" in r.text
    svc.resume_customer(1)
    row = next(p for p in api.get("/plans").json() if p["id"] == pid)
    assert "owner_hold" not in row


def test_card_texts_under_hold():
    m = plan_missed_text("דנה", 1, 3, 40000, "2026-12-01", 120000, still_paused=True, owner_hold="minor")
    assert "קטין/ה" in m and "להציע הסדר חדש" not in m
    c = plan_corrupt_text("דנה", "approved", still_paused=True, owner_hold="insolvency")
    assert "חדלות פירעון" in c and "להציע הסדר חדש" not in c
    # בלי סימון — ביט-זהה לנוסח הקודם
    assert "אפשר גם להציע הסדר חדש" in plan_missed_text("דנה", 1, 3, 40000, "2026-12-01", 120000)
    assert "אפשר להציע הסדר חדש" in plan_corrupt_text("דנה", "approved")
