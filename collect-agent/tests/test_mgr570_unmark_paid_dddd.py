"""מנהל 570 (מבקר 366🟡 DDDD): «שולם» ידני שסומן בטעות היה סופי — אין ביטול, הסנכרון לא פותח, «נגבה» סופר.
עכשיו `reopen_invoice` + POST /invoices/{iid}/unmark-paid (בעל העסק בלבד): החשבונית חוזרת לגבייה, הסנכרון שוב
קובע לפי המקור, ותזכורת חוזרת **כטיוטה לאישור** בתכנון הבא."""
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from app import totp
from app.main import create_app
from app.secretbox import generate_key
from app.users import Users
from tests.conftest import OWNER_TOKEN

PW = "correct-horse-battery-9"


def _marked(svc):
    svc.sync()
    svc.plan()
    iid = svc.db.one("SELECT id FROM invoices WHERE number='1001'")["id"]
    svc.mark_paid_outside(iid, "owner")
    return iid


def test_reopen_restores_collection(svc, fake_gi, clock):
    iid = _marked(svc)
    inv = svc.reopen_invoice(iid, "owner")
    assert inv["status"] == "open" and inv["owner_paid_at"] is None and inv["closed_at"] is None
    a = svc.db.one("SELECT detail FROM audit WHERE action='invoice_mark_paid_undone'")
    assert a is not None and '"number": "1001"' in a["detail"]
    clock.now += timedelta(days=7)
    svc.sync()
    assert svc.db.one("SELECT status FROM invoices WHERE id=?", (iid,))["status"] == "open"


def test_reopen_then_source_closed_closes_again(svc, fake_gi, clock):
    iid = _marked(svc)
    svc.reopen_invoice(iid, "owner")
    fake_gi.docs[:] = [d for d in fake_gi.docs if str(d.get("number")) != "1001"]
    clock.now += timedelta(days=1)
    svc.sync()
    assert svc.db.one("SELECT status FROM invoices WHERE id=?", (iid,))["status"] == "closed"


def test_reopen_twice_and_not_marked_refused(svc, fake_gi, clock):
    iid = _marked(svc)
    svc.reopen_invoice(iid, "owner")
    with pytest.raises(ValueError):
        svc.reopen_invoice(iid, "owner")   # כבר פתוחה
    with pytest.raises(KeyError):
        svc.reopen_invoice(99999, "owner")


def test_closed_by_source_not_reopenable(svc, fake_gi, clock):
    svc.sync()
    iid = svc.db.one("SELECT id FROM invoices WHERE number='1001'")["id"]
    svc.db.x("UPDATE invoices SET status='closed', closed_at='2026-01-01' WHERE id=?", (iid,))
    with pytest.raises(ValueError):
        svc.reopen_invoice(iid, "owner")


def test_purged_not_reopenable(svc, fake_gi, clock):
    iid = _marked(svc)
    svc.db.x("UPDATE invoices SET purged_at='2026-01-01' WHERE id=?", (iid,))
    with pytest.raises(ValueError):
        svc.reopen_invoice(iid, "owner")
    assert svc.db.one("SELECT status FROM invoices WHERE id=?", (iid,))["status"] == "closed"


def _api(svc, clock, monkeypatch):
    monkeypatch.setenv("COLLECT_MASTER_KEYS", f"k1:{generate_key()}")
    u = Users(svc.db, svc.clock)
    regs = {"owner": u.create("owner@s.example", "בעלים", PW), "staff": u.create("staff@s.example", "עובד", PW)}
    monkeypatch.setenv("REQUIRE_USER_LOGIN", "1")
    api = TestClient(create_app(svc, owner_token=OWNER_TOKEN))

    def hdr(who):
        tok = api.post("/auth/login", json={"email": f"{who}@s.example", "password": PW,
                                            "code": totp.code_at(regs[who]["totp_secret"], clock().timestamp())})
        return {"Authorization": f"Bearer {tok.json()['token']}"}
    return api, hdr


def test_api_owner_only(svc, fake_gi, clock, monkeypatch):
    api, hdr = _api(svc, clock, monkeypatch)
    iid = _marked(svc)
    hs, ho = hdr("staff"), hdr("owner")   # כניסה אחת לכל משתמש (TOTP חד-פעמי לחלון)
    r = api.post(f"/invoices/{iid}/unmark-paid", headers=hs)
    assert r.status_code == 403
    assert svc.db.one("SELECT status FROM invoices WHERE id=?", (iid,))["status"] == "closed"
    assert svc.db.one("SELECT 1 FROM audit WHERE action='invoice_mark_paid_undo_refused'") is not None
    r = api.post(f"/invoices/{iid}/unmark-paid", headers=ho)
    assert r.status_code == 200 and r.json()["status"] == "open"
    assert api.post(f"/invoices/{iid}/unmark-paid", headers=ho).status_code in (400, 409, 422)



def test_dashboard_flags_marked_and_ui_has_button(svc, fake_gi, clock):
    iid = _marked(svc)
    row = next(r for r in svc.dashboard()["invoices"] if r["invoice_id"] == iid)
    assert row["owner_marked_paid"] is True
    svc.reopen_invoice(iid, "owner")
    row = next(r for r in svc.dashboard()["invoices"] if r["invoice_id"] == iid)
    assert row["owner_marked_paid"] is False
    from pathlib import Path
    ui = (Path(__file__).resolve().parents[1] / "app" / "ui.html").read_text(encoding="utf-8")
    assert "/unmark-paid" in ui and "unmark-owner-only" in ui
