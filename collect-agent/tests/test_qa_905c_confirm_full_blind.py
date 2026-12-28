"""גבי בדיקות · 28.12 — בדיקה עיוורת לזרימת confirm_full של שארית 905 (ג) (backend 55430608).

מהמפרט (הודעת Grok + docstring של `mark_paid_outside`), לא מהמימוש. משלים את
`test_backend_mark_paid_over_stated_remainder_905c.py` בקצוות שלא נבדקו שם:
(א) הזרימה המלאה של הממשק: false ⇒ 409 + כותרת, ואז true ⇒ 200, החשבונית נסגרת והתזכורות מבוטלות.
(ב) ב-409 שום דבר לא זז: החשבונית פתוחה, אין audit, התזכורות חיות, הכרטיס נשאר פתוח.
(ג) `confirm_full` שאינו boolean ("false" / 0 / null) ⇒ כמו בלי גוף (סוגר) — לא 409.
(ד) בלי גוף בכלל ⇒ ההתנהגות הישנה: 200 וסגירה גם כשיש יתרה מוצהרת; בלי הכותרת.
(ה) הכותרת לא מופיעה ב-409 אחר («כבר לא פתוחה») ולא ב-200."""
from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from tests.conftest import AUTH, OWNER_TOKEN
from tests.test_design_legal_s4_s6_owner import _inbound

REM = "שילמתי, לא הכל — חסר 300"
HDR = "X-Gabi-Needs-Confirm"


@pytest.fixture
def client(svc):
    return TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)


def _iid(svc):
    return svc.db.one("SELECT id FROM invoices WHERE customer_id=1 AND status='open' ORDER BY id")["id"]


def _status(svc, iid):
    return svc.db.one("SELECT status FROM invoices WHERE id=?", (iid,))["status"]


def _audits(svc, iid):
    rows = svc.db.q("SELECT detail FROM audit WHERE action='invoice_marked_paid'")
    return [d for d in (json.loads(r["detail"]) for r in rows) if d.get("invoice") == iid]


def _live_reminders(svc, iid):
    # «חיה» = עדיין יכולה לצאת (ממתינה לאישור / מאושרת); תזכורת שכבר נשלחה (sent / sent_dry_run) אינה חיה
    return svc.db.one("SELECT COUNT(*) n FROM reminders WHERE invoice_id=? AND status IN ('pending','approved')",
                      (iid,))["n"]


def _open_cards(svc):
    return svc.db.one("SELECT COUNT(*) n FROM messages WHERE customer_id=1 AND needs_owner=1")["n"]


def test_ui_flow_false_then_true(client, svc):
    _inbound(client, REM)
    iid = _iid(svc)
    r1 = client.post(f"/invoices/{iid}/mark-paid", json={"confirm_full": False})
    assert r1.status_code == 409 and r1.headers.get(HDR) == "stated_remainder"
    r2 = client.post(f"/invoices/{iid}/mark-paid", json={"confirm_full": True})
    assert r2.status_code == 200 and HDR not in r2.headers
    assert _status(svc, iid) == "closed" and _live_reminders(svc, iid) == 0
    a, = _audits(svc, iid)
    assert a.get("stated_remainder") is True and a.get("confirmed_full") is True


def test_409_changes_nothing(client, svc):
    _inbound(client, REM)
    iid = _iid(svc)
    before = (_live_reminders(svc, iid), _open_cards(svc))
    r = client.post(f"/invoices/{iid}/mark-paid", json={"confirm_full": False})
    assert r.status_code == 409
    assert _status(svc, iid) == "open" and _audits(svc, iid) == []
    assert (_live_reminders(svc, iid), _open_cards(svc)) == before


@pytest.mark.parametrize("val", ["false", 0, None, "no"])
def test_non_bool_confirm_is_legacy(client, svc, val):
    _inbound(client, REM)
    iid = _iid(svc)
    r = client.post(f"/invoices/{iid}/mark-paid", json={"confirm_full": val})
    assert r.status_code == 200, r.text
    assert _status(svc, iid) == "closed"


def test_no_body_legacy_closes_without_header(client, svc):
    _inbound(client, REM)
    iid = _iid(svc)
    r = client.post(f"/invoices/{iid}/mark-paid")
    assert r.status_code == 200 and HDR not in r.headers
    assert _status(svc, iid) == "closed"


def test_header_absent_on_other_409(client, svc):
    _inbound(client, REM)
    iid = _iid(svc)
    assert client.post(f"/invoices/{iid}/mark-paid", json={"confirm_full": True}).status_code == 200
    r = client.post(f"/invoices/{iid}/mark-paid", json={"confirm_full": False})
    assert r.status_code == 409 and HDR not in r.headers
