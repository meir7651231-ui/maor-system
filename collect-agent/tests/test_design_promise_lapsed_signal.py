"""גבי עיצוב 20.12 (מבקר 333ℹ️ — החלק של העיצוב): הבטחה שנשברה.

«אשלם ביום חמישי» (13.11) ⇒ השהיה; חמישי עבר בלי תשלום ⇒ `pause_expired` ⇒ התזכורת הבאה היא תזכורת רגילה, ובעל העסק
מאשר אותה בלי לדעת שהלקוח הבטיח תאריך ולא עמד בו. עכשיו `promise_lapsed` (תאריך ההבטחה) בתצוגות `summary`/`list`
של `/reminders` ⇒ אות בתור האישורים ובתצוגת התזכורת. **הנוסח ללקוח לא משתנה** (הצעת המוצר עצמה ממתינה).
"""
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from tests.conftest import AUTH, OWNER_TOKEN
from tests.test_flow import first_cycle


@pytest.fixture
def api(svc):
    return TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)


def _lapsed(api, status="pending_approval"):
    out = {}
    for view in ("summary", "list"):
        out[view] = {r["id"]: r.get("promise_lapsed") for r in
                     api.get(f"/reminders?status={status}&view={view}").json()}
    return out


def _promise_then_lapse(api, svc, clock):
    ids = first_cycle(api)
    api.post(f"/reminders/{ids[0]}/approve")
    api.post("/dispatch")
    r = api.post("/inbound", json={"sender": "0501234567", "text": "אשלם ביום חמישי"}).json()
    assert r["intent"] == "promise" and r["pause_until"] == "2026-11-13"
    clock.now += timedelta(days=8)                        # 16.11 — עבר בלי תשלום
    created = api.post("/plan").json()["created"]
    mine = [i for i in created if svc._invoice(svc._reminder(i)["invoice_id"])["customer_id"] == 1]
    assert mine
    return mine[0]


def test_reminder_after_lapsed_promise_carries_the_date(api, svc, clock):
    rid = _promise_then_lapse(api, svc, clock)
    got = _lapsed(api)
    assert got["summary"][rid] == "2026-11-13"
    assert got["list"][rid] == "2026-11-13"


def test_other_customers_and_plain_reminders_have_no_field(api, svc, clock):
    rid = _promise_then_lapse(api, svc, clock)
    for view, rows in _lapsed(api).items():
        assert all(v is None for k, v in rows.items() if k != rid), view
    raw = api.get("/reminders?status=pending_approval&view=summary").json()
    assert all("promise_lapsed" not in r for r in raw if r["id"] != rid)   # שדה קיים רק כשנכון


def test_signal_clears_once_a_reminder_was_sent_after_the_lapse(api, svc, clock):
    rid = _promise_then_lapse(api, svc, clock)
    api.post(f"/reminders/{rid}/approve")
    api.post("/dispatch")
    assert svc._reminder(rid)["sent_at"]
    clock.now += timedelta(days=10)
    api.post("/plan")
    rows = api.get("/reminders?status=pending_approval&view=summary").json()
    assert all("promise_lapsed" not in r for r in rows), rows


def test_customer_text_unchanged(api, svc, clock):
    """עודכן 21.12 (הכרעת Grok — הנוסח ללקוח מומש, `tests/test_mgr333_promise_lapsed_customer_text.py`): התזכורת
    מזכירה את התאריך בנוסח מנומס ולא מאשים — בלי המילה «הבטחה»/«הבטחת»."""
    rid = _promise_then_lapse(api, svc, clock)
    body = svc._reminder(rid)["body"]
    assert "ציינת שתוכל/י לשלם עד 13.11" in body and "הבטח" not in body


def test_corrupt_audit_does_not_break_the_list(api, svc, clock):
    rid = _promise_then_lapse(api, svc, clock)
    svc.db.x("INSERT INTO audit (at, actor, action, detail) VALUES (?,?,?,?)",
             ("2026-11-17T00:00:00", "system", "pause_expired", "{not json"))
    assert _lapsed(api)["summary"][rid] == "2026-11-13"
