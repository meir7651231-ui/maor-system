"""שארית 905 (ג) · ממצא עיצוב 25.12 → backend: הלקוח/ה כתב/ה «שילמתי, לא הכל — חסר 300», ובכרטיס הכפתור הירוק
«✓ שולם» סוגר את **כל** החשבונית (אין סגירה חלקית) ⇒ 300 ₪ שהלקוח/ה עצמו/ה אמר/ה שחייב/ת נעלמים מהגבייה.

השרת (בלי לשבור לקוח קיים):
  · `POST /invoices/{iid}/mark-paid` בלי גוף ⇒ בדיוק כמו קודם (הלחיצה הכפולה בממשק היא האישור).
  · `{"confirm_full": false}` ויש יתרה מוצהרת בכרטיס פתוח ⇒ 409 + `X-Gabi-Needs-Confirm: stated_remainder`, הסכום
    בהודעה — **שום דבר לא נסגר**; `{"confirm_full": true}` ⇒ נסגרת.
  · כל סגירה מעל יתרה מוצהרת: audit `stated_remainder` + `confirmed_full`, והתשובה מחזירה `stated_remainder_text`.
  · בלי יתרה מוצהרת (תשלום רגיל / «שילמתי 900») ⇒ גם `confirm_full=false` סוגר כרגיל, בלי שדה חדש.
"""
from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from tests.conftest import AUTH, OWNER_TOKEN
from tests.test_design_legal_s4_s6_owner import _inbound


@pytest.fixture
def client(svc):
    return TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)


def _open_iid(svc, cid=1):
    return svc.db.one("SELECT id FROM invoices WHERE customer_id=? AND status='open' ORDER BY id", (cid,))["id"]


def _status(svc, iid):
    return svc.db.one("SELECT status FROM invoices WHERE id=?", (iid,))["status"]


def _audit(svc, iid):
    rows = svc.db.q("SELECT detail FROM audit WHERE action='invoice_marked_paid' ORDER BY id")
    return [d for d in (json.loads(r["detail"]) for r in rows) if d.get("invoice") == iid]


REM = "שילמתי, לא הכל — חסר 300"


def test_check_requested_and_stated_remainder_blocks_with_header(client, svc):
    _inbound(client, REM)
    iid = _open_iid(svc)
    r = client.post(f"/invoices/{iid}/mark-paid", json={"confirm_full": False})
    assert r.status_code == 409, r.text
    assert r.headers.get("X-Gabi-Needs-Confirm") == "stated_remainder"
    assert "300 ₪" in r.json()["detail"] and "כל החשבונית" in r.json()["detail"]
    assert _status(svc, iid) == "open" and _audit(svc, iid) == []


def test_confirm_full_closes_and_audits(client, svc):
    _inbound(client, REM)
    iid = _open_iid(svc)
    r = client.post(f"/invoices/{iid}/mark-paid", json={"confirm_full": True})
    assert r.status_code == 200, r.text
    assert r.json()["stated_remainder_text"] == "300 ₪"
    assert _status(svc, iid) == "closed"
    a = _audit(svc, iid)[-1]
    assert a["stated_remainder"] is True and a["confirmed_full"] is True


def test_legacy_call_without_body_unchanged_but_traced(client, svc):
    _inbound(client, REM)
    iid = _open_iid(svc)
    r = client.post(f"/invoices/{iid}/mark-paid")
    assert r.status_code == 200, r.text
    assert _status(svc, iid) == "closed" and r.json()["stated_remainder_text"] == "300 ₪"
    a = _audit(svc, iid)[-1]
    assert a["stated_remainder"] is True and a["confirmed_full"] is False


@pytest.mark.parametrize("text", ["שילמתי אתמול בהעברה בנקאית", "שילמתי 900"])
def test_no_stated_remainder_check_does_not_block(client, svc, text):
    _inbound(client, text)
    iid = _open_iid(svc)
    r = client.post(f"/invoices/{iid}/mark-paid", json={"confirm_full": False})
    assert r.status_code == 200, r.text
    assert "stated_remainder_text" not in r.json() and _status(svc, iid) == "closed"
    assert "stated_remainder" not in _audit(svc, iid)[-1]


def test_handled_card_no_longer_counts(client, svc):
    _inbound(client, REM)
    svc.db.x("UPDATE drafts SET status='rejected' WHERE customer_id=1")
    iid = _open_iid(svc)
    r = client.post(f"/invoices/{iid}/mark-paid", json={"confirm_full": False})
    assert r.status_code == 200 and _status(svc, iid) == "closed"


@pytest.mark.parametrize("body", [{"confirm_full": "no"}, {"confirm_full": 0}, [1], "x"])
def test_malformed_body_is_legacy(client, svc, body):
    _inbound(client, REM)
    iid = _open_iid(svc)
    r = client.post(f"/invoices/{iid}/mark-paid", json=body)
    assert r.status_code == 200 and _status(svc, iid) == "closed"


def test_double_click_after_confirm_still_409_already_closed(client, svc):
    _inbound(client, REM)
    iid = _open_iid(svc)
    assert client.post(f"/invoices/{iid}/mark-paid", json={"confirm_full": True}).status_code == 200
    r = client.post(f"/invoices/{iid}/mark-paid", json={"confirm_full": True})
    assert r.status_code == 409 and "X-Gabi-Needs-Confirm" not in r.headers


def test_service_helper(svc, client):
    assert svc.stated_remainder_open(1) is None
    _inbound(client, REM)
    assert svc.stated_remainder_open(1) == "300 ₪"


def test_service_without_conversation_module_marks_paid(svc):
    """בלי מודול השיחה אין טבלת drafts — «שולם» עובד כרגיל (נתפס בסוויטה: 57 נכשלו בגרסה הראשונה)."""
    svc.sync()
    assert not svc.db.one("SELECT 1 FROM sqlite_master WHERE name='drafts'")
    iid = svc.db.one("SELECT id FROM invoices WHERE status='open' ORDER BY id")["id"]
    assert svc.stated_remainder_open(1) is None
    assert svc.mark_paid_outside(iid, confirm_full=False)["status"] == "closed"


def test_invalid_json_body_is_legacy(client, svc):
    _inbound(client, REM)
    iid = _open_iid(svc)
    r = client.post(f"/invoices/{iid}/mark-paid", content=b"{", headers={"Content-Type": "application/json"})
    assert r.status_code == 200 and _status(svc, iid) == "closed"
