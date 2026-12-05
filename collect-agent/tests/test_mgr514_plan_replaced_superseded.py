"""מנהל 514 (מבקר 324ℹ️) — פריסה שהלקוח החליף מסומנת `superseded`, לא `rejected`.

לפני: `/p/{code}` — בקשת פריסה ב-3 תשלומים ואז (חזרה אחורה) ב-6 ⇒ ההסדר הראשון סומן `rejected` — אותו סטטוס
כמו «בעל העסק סירב» / «הלקוח דחה את ההצעה». בדוח/ביומן זה נראה כמו סירוב, למרות שהלקוח רק שינה את בקשתו.
אחרי: `superseded` + רישום `plan_replaced_by_customer` ביומן (אילו הסדרים הוחלפו). דחייה אמיתית
(הלקוח דוחה הצעה שנשלחה, הצעה שהתיישנה בתור) נשארת `rejected` — נבדק בקבצים הקיימים.
"""
from __future__ import annotations

import json

import pytest

from tests.test_landing_prg import _setup

FORM = {"content-type": "application/x-www-form-urlencoded"}


def _statuses(svc):
    return [p["status"] for p in svc.db.q("SELECT status FROM plans ORDER BY id")]


def test_replaced_request_is_superseded_not_rejected(svc):
    api, code = _setup(svc)
    api.post(f"/p/{code}/plan", content="n=3", headers=FORM)
    api.post(f"/p/{code}/plan", content="n=6", headers=FORM)
    assert _statuses(svc) == ["superseded", "proposed"]
    assert "rejected" not in _statuses(svc)


def test_replacement_is_audited_with_plan_ids(svc):
    api, code = _setup(svc)
    api.post(f"/p/{code}/plan", content="n=3", headers=FORM)
    first = svc.db.one("SELECT id FROM plans")["id"]
    api.post(f"/p/{code}/plan", content="n=6", headers=FORM)
    rows = svc.db.q("SELECT actor, detail FROM audit WHERE action='plan_replaced_by_customer'")
    assert len(rows) == 1 and rows[0]["actor"] == "customer"
    assert json.loads(rows[0]["detail"])["plans"] == [first]
    # לא נרשם כ«הלקוח דחה»
    assert not svc.db.q("SELECT 1 FROM audit WHERE action='plan_rejected_by_customer'")


def test_three_requests_chain(svc):
    api, code = _setup(svc)
    for n in (2, 3, 6):
        api.post(f"/p/{code}/plan", content=f"n={n}", headers=FORM)
    assert _statuses(svc) == ["superseded", "superseded", "proposed"]
    assert svc.db.one("SELECT COUNT(*) n FROM audit WHERE action='plan_replaced_by_customer'")["n"] == 2


def test_same_request_twice_no_replacement(svc):
    """דדופ (210) — אותה בקשה פעמיים לא מחליפה ולא כותבת ליומן."""
    api, code = _setup(svc)
    api.post(f"/p/{code}/plan", content="n=3", headers=FORM)
    api.post(f"/p/{code}/plan", content="n=3", headers=FORM)
    assert _statuses(svc) == ["proposed"]
    assert not svc.db.q("SELECT 1 FROM audit WHERE action='plan_replaced_by_customer'")


def test_owner_approving_replaced_plan_says_replaced(svc):
    api, code = _setup(svc)
    api.post(f"/p/{code}/plan", content="n=3", headers=FORM)
    first = svc.db.one("SELECT id FROM plans")["id"]
    api.post(f"/p/{code}/plan", content="n=6", headers=FORM)
    with pytest.raises(ValueError, match="הוחלפה"):
        svc.approve_plan(first)
    assert svc.db.one("SELECT status FROM plans WHERE id=?", (first,))["status"] == "superseded"


def test_source_guard_replace_branch_uses_superseded():
    from pathlib import Path

    src = (Path(__file__).resolve().parents[1] / "app" / "inbox.py").read_text(encoding="utf-8")
    assert "UPDATE plans SET status='rejected' WHERE customer_id=? AND status='proposed'" not in src
    assert "UPDATE plans SET status='superseded' WHERE customer_id=? AND status='proposed'" in src


def test_sms_different_request_supersedes_but_sent_offer_counter_is_rejected(svc):
    """בשיחה: «אפשר 4?» אחרי בקשה שעוד לא אושרה ⇒ superseded (test_inbox); הצעה שבעל העסק **שלח** ונענתה
    בהצעה נגדית ⇒ rejected כמו קודם
    (test_conversation_wiring::test_counter_offer_after_sent_offer_retires_the_sent_one)."""
    from tests.test_conversation_wiring import DANA, _offer_sent

    svc.sync()
    pid = _offer_sent(svc)
    r = svc.inbound("sms", DANA, "אפשר 6 תשלומים?")
    st = {p["id"]: p["status"] for p in svc.db.q("SELECT id, status FROM plans")}
    assert st == {pid: "rejected", r["plan_id"]: "proposed"}
    r2 = svc.inbound("sms", DANA, "בעצם אפשר 4 תשלומים?")
    st = {p["id"]: p["status"] for p in svc.db.q("SELECT id, status FROM plans")}
    if r2.get("plan_id") and r2["plan_id"] != r["plan_id"]:
        assert st[r["plan_id"]] == "superseded"           # הבקשה הקודמת של הלקוח הוחלפה, לא נדחתה
    assert st[pid] == "rejected"
