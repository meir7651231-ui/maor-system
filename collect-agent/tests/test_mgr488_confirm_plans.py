"""מנהל 488 (מבקר 305🟡 J + 🟡 I).

J · עסק חדש אישר את רשימת הפתוחות ⇒ נשאר עם «0 תזכורות מוכנות» + «אין מה לאשר — הכול מטופל ✨» מול חוב
באיחור, עד ה-cron של הבוקר. עכשיו `confirm_open_list` מכין מיד תזכורות **לאישור** ללקוחות של החשבוניות
שאושרו — אותו `_plan_customer` של ה-cron, בלי שליחה. «שולמה» לא מתוזכרת; ניסיון לא פעיל ⇒ כלום; לקוח שלא
נגעו בו נשאר ל-cron; ה-cron שאחרי לא מכפיל.
I · כותרת מסך החשבוניות — נבדקת ב-web/tests/lib.check.ts (invoicesSourceLine).
"""
from __future__ import annotations

from pathlib import Path

import pytest

pytestmark = pytest.mark.open_review


def _pending(svc):
    return [x["id"] for x in svc.open_list()["pending"]]


def _reminders(svc):
    return svc.db.q("SELECT r.id, r.status, i.customer_id FROM reminders r JOIN invoices i ON i.id=r.invoice_id")


def test_gate_is_on(svc):
    assert svc.s.open_review


def test_confirm_prepares_pending_approval_reminders(svc):
    svc.sync()
    assert svc.plan() == []            # השער: לפני אישור אין תזכורות
    pend = _pending(svc)
    out = svc.confirm_open_list(pend, [], plan_now=True)
    rows = _reminders(svc)
    assert out["planned"] and rows
    assert {r["status"] for r in rows} == {"pending_approval"}   # לא שולח — רק ממתין לאישור
    assert sorted(out["planned"]) == sorted(r["id"] for r in rows)


def test_cron_after_confirm_does_not_duplicate(svc):
    svc.sync()
    svc.confirm_open_list(_pending(svc), [], plan_now=True)
    n = len(_reminders(svc))
    assert svc.plan() == []
    assert len(_reminders(svc)) == n


def test_paid_only_prepares_nothing(svc):
    svc.sync()
    out = svc.confirm_open_list([], _pending(svc), plan_now=True)
    assert out["planned"] == [] and not _reminders(svc)


def test_only_confirmed_customers_are_planned(svc):
    svc.sync()
    pend = _pending(svc)
    cust = {i: svc._invoice(i)["customer_id"] for i in pend}
    first = pend[0]
    out = svc.confirm_open_list([first], [], plan_now=True)
    assert out["planned"]
    assert {r["customer_id"] for r in _reminders(svc)} == {cust[first]}


def test_inactive_trial_prepares_nothing(svc, monkeypatch):
    svc.sync()
    monkeypatch.setattr(svc, "trial", lambda: {"active": False})
    out = svc.confirm_open_list(_pending(svc), [], plan_now=True)
    assert out["planned"] == [] and not _reminders(svc)
    assert out["confirmed"]            # האישור עצמו נרשם


def test_internal_callers_unchanged(svc):
    svc.sync()
    out = svc.confirm_open_list(_pending(svc), [])   # בלי plan_now ⇒ כמקודם: ה-cron מכין
    assert out["planned"] == [] and not _reminders(svc)
    assert svc.plan()


def test_api_confirm_plans_now(svc):
    from fastapi.testclient import TestClient

    from app.main import create_app
    from tests.conftest import AUTH, OWNER_TOKEN
    svc.sync()
    api = TestClient(create_app(svc, owner_token=OWNER_TOKEN))
    r = api.post("/open-list/confirm", json={"still_open": _pending(svc), "paid": []}, headers=AUTH)
    assert r.status_code == 200 and r.json()["planned"]
    assert api.get("/reminders?status=pending_approval&view=summary", headers=AUTH).json()


def test_source_guard():
    src = (Path(__file__).resolve().parents[1] / "app" / "service.py").read_text(encoding="utf-8")
    body = src.split("def _plan_after_confirm", 1)[1].split("\n    def ", 1)[0]
    assert "_plan_customer" in body and 'trial()["active"]' in body
    assert "send" not in body.replace("שולח", "")   # אין שליחה מתוך האישור
    main = (Path(__file__).resolve().parents[1] / "app" / "main.py").read_text(encoding="utf-8")
    assert "plan_now=True" in main
