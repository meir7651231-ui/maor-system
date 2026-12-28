"""גבי בדיקות · 28.12 — בדיקה עיוורת: ביטול תזכורת **ממתינה** (pending_approval / approved) לפני שיצאה.

השלמה לפער שנפתח ב-`test_qa_905c_confirm_full_blind.py`: שם התזכורת היחידה כבר נשלחה לפני הסגירה, ולכן «התזכורות
מבוטלות» לא נבדק בפועל. כאן התזכורת עוד לא יצאה, ובכל מסלול נבדק גם שה-dispatch הבא **לא שולח** כלום ללקוח:
(א) ביטול לפני שליחה — דחייה של בעל העסק (`/reminders/{id}/reject`), גם אחרי אישור.
(ב) ביטול אחרי תשלום — «✓ שולם» מהדשבורד (בלי גוף / confirm_full:true), וסגירה במקור (סנכרון / לפני השליחה).
(ג) ביטול בהסרה מהרשימה — הסרה ע"י בעל העסק (`/customers/{cid}/opt-out`) ובקשת הסרה מהלקוח (inbound).
בקרה: בלי אירוע — התזכורת המאושרת יוצאת (הבדיקה לא ריקה)."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.channels import sent_mark, sent_since
from app.main import create_app
from tests.conftest import AUTH, OWNER_TOKEN

LIVE = ("pending_approval", "approved")


@pytest.fixture
def api(svc):
    return TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)


def _setup(api, svc, approve: bool):
    api.post("/sync")
    ids = api.post("/plan").json()["created"]
    rid = ids[0]
    r = svc.db.one("SELECT r.invoice_id, i.customer_id FROM reminders r JOIN invoices i ON i.id=r.invoice_id "
                   "WHERE r.id=?", (rid,))
    if approve:
        assert api.post(f"/reminders/{rid}/approve").status_code == 200
    assert _st(svc, rid) == ("approved" if approve else "pending_approval")
    return rid, r["invoice_id"], r["customer_id"]


def _st(svc, rid):
    return svc.db.one("SELECT status FROM reminders WHERE id=?", (rid,))["status"]


def _sent_to_customer(api, svc, cid):
    mark = sent_mark(svc.sender.sent)
    api.post("/dispatch")
    c = svc.db.one("SELECT phone, email FROM customers WHERE id=?", (cid,))
    to = {c["phone"], c["email"]} - {None, ""}
    return [m for m in sent_since(svc.sender.sent, mark) if m["to"] in to]


def _live(svc, cid):
    return svc.db.one("SELECT COUNT(*) n FROM reminders r JOIN invoices i ON i.id=r.invoice_id "
                      "WHERE i.customer_id=? AND r.status IN (?,?)", (cid, *LIVE))["n"]


def test_control_approved_reminder_goes_out(api, svc):
    rid, _, cid = _setup(api, svc, approve=True)
    assert _sent_to_customer(api, svc, cid), "בקרה: בלי אירוע התזכורת חייבת לצאת"


# (א) ביטול לפני שליחה
@pytest.mark.parametrize("approve", [False, True], ids=["pending", "approved"])
def test_owner_reject_before_send(api, svc, approve):
    rid, iid, cid = _setup(api, svc, approve)
    num = svc.db.one("SELECT number FROM invoices WHERE id=?", (iid,))["number"]
    assert api.post(f"/reminders/{rid}/reject").status_code == 200
    assert _st(svc, rid) not in LIVE
    assert not [m for m in _sent_to_customer(api, svc, cid) if num in m["body"]]


# (ב) ביטול אחרי תשלום
@pytest.mark.parametrize("approve", [False, True], ids=["pending", "approved"])
@pytest.mark.parametrize("body", [None, {"confirm_full": True}], ids=["nobody", "confirm_full"])
def test_mark_paid_cancels_pending(api, svc, approve, body):
    rid, iid, cid = _setup(api, svc, approve)
    kw = {} if body is None else {"json": body}
    assert api.post(f"/invoices/{iid}/mark-paid", **kw).status_code == 200
    assert _st(svc, rid) == "cancelled"
    assert _live(svc, cid) == 0
    assert _sent_to_customer(api, svc, cid) == []


@pytest.mark.parametrize("approve", [False, True], ids=["pending", "approved"])
def test_paid_at_source_then_sync_cancels(api, svc, fake_gi, approve):
    rid, iid, cid = _setup(api, svc, approve)
    num = svc.db.one("SELECT number FROM invoices WHERE id=?", (iid,))["number"]
    next(d for d in fake_gi.docs if str(d.get("number")) == str(num))["status"] = 1
    api.post("/sync")
    assert _st(svc, rid) not in LIVE
    assert _sent_to_customer(api, svc, cid) == []


def test_paid_at_source_without_sync_blocked_at_dispatch(api, svc, fake_gi):
    """נסגר במקור בין האישור לשליחה, בלי סנכרון ביניהם ⇒ הבדיקה שלפני השליחה עוצרת."""
    rid, iid, cid = _setup(api, svc, approve=True)
    num = svc.db.one("SELECT number FROM invoices WHERE id=?", (iid,))["number"]
    next(d for d in fake_gi.docs if str(d.get("number")) == str(num))["status"] = 1
    assert _sent_to_customer(api, svc, cid) == []
    assert _st(svc, rid) not in ("approved", "sent", "sent_dry_run")


# (ג) ביטול בהסרה מהרשימה
@pytest.mark.parametrize("approve", [False, True], ids=["pending", "approved"])
def test_owner_opt_out_cancels(api, svc, approve):
    rid, _, cid = _setup(api, svc, approve)
    assert api.post(f"/customers/{cid}/opt-out").status_code == 200
    assert _st(svc, rid) not in LIVE and _live(svc, cid) == 0
    assert _sent_to_customer(api, svc, cid) == []


@pytest.mark.parametrize("approve", [False, True], ids=["pending", "approved"])
def test_customer_stop_cancels(api, svc, approve):
    rid, _, cid = _setup(api, svc, approve)
    phone = svc.db.one("SELECT phone FROM customers WHERE id=?", (cid,))["phone"]
    api.post("/inbound", json={"sender": phone, "text": "הסירו אותי מהרשימה"})
    assert _st(svc, rid) not in LIVE and _live(svc, cid) == 0
    assert _sent_to_customer(api, svc, cid) == []
