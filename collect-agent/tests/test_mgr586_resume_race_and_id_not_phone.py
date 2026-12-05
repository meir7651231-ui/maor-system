"""מנהל 586 · סגירת VVVV 🟠 + UUUU 🟡 (מבקר 377).

VVVV: שער 191א («רק בעל העסק מבטל השהיית-בעלים») נבדק עכשיו גם בתוך `resume_customer`, על אותה קריאה שה-CAS
משתמש בה ⇒ השהיית-בעלים שנסמנה באמצע בקשת «חידוש» של עובד/ת לא נמחקת.
UUUU: `_phone_candidates` מקבל רק תבנית טלפון ישראלי תקינה ⇒ ת״ז/9-ספרות-נייד/IBAN לא «טלפון זר».
"""
import pytest

from app.service import CollectService as C
from app.service import OwnerOnly
from tests.test_critic_round344_team_concurrency import _api


def _cid(svc):
    return svc.db.one("SELECT id FROM customers WHERE external_id='cl1'")["id"]


def _uid(svc, email):
    return svc.db.one("SELECT id FROM users WHERE email=?", (email,))["id"]


def test_service_refuses_staff_actor_on_owner_hold(svc, clock, monkeypatch):
    _api(svc, clock, monkeypatch)
    cid = _cid(svc)
    svc.db.x("UPDATE customers SET paused_reason='deceased' WHERE id=?", (cid,))
    with pytest.raises(OwnerOnly):
        svc.resume_customer(cid, f"user:{_uid(svc, 'staff@s.example')}")
    assert svc.db.one("SELECT paused_reason FROM customers WHERE id=?", (cid,))["paused_reason"] == "deceased"


@pytest.mark.parametrize("actor", ["owner", "cli"])
def test_service_non_user_actors_are_owner(svc, clock, monkeypatch, actor):
    _api(svc, clock, monkeypatch)
    cid = _cid(svc)
    svc.db.x("UPDATE customers SET paused_reason='minor' WHERE id=?", (cid,))
    svc.resume_customer(cid, actor)
    assert svc.db.one("SELECT paused_reason FROM customers WHERE id=?", (cid,))["paused_reason"] is None


def test_owner_user_resumes_but_demoted_or_unknown_user_cannot(svc, clock, monkeypatch):
    _api(svc, clock, monkeypatch)
    cid = _cid(svc)
    svc.db.x("UPDATE customers SET paused_reason='insolvency' WHERE id=?", (cid,))
    with pytest.raises(OwnerOnly):
        svc.resume_customer(cid, "user:99999")
    with pytest.raises(OwnerOnly):
        svc.resume_customer(cid, "user:abc")
    svc.db.x("UPDATE users SET role='staff' WHERE email='owner@s.example'")
    with pytest.raises(OwnerOnly):
        svc.resume_customer(cid, f"user:{_uid(svc, 'owner@s.example')}")
    svc.db.x("UPDATE users SET role='owner' WHERE email='owner@s.example'")
    svc.resume_customer(cid, f"user:{_uid(svc, 'owner@s.example')}")
    assert svc.db.one("SELECT paused_reason FROM customers WHERE id=?", (cid,))["paused_reason"] is None


def test_race_returns_403_and_audits(svc, clock, monkeypatch):
    api, hdr = _api(svc, clock, monkeypatch)
    o, s = hdr("owner"), hdr("staff")
    cid = _cid(svc)
    svc.db.x("UPDATE customers SET paused_reason='distress' WHERE id=?", (cid,))
    real = svc.resume_customer

    def owner_lands_first(customer_id, actor="owner"):
        assert api.post(f"/customers/{cid}/hold", json={"reason": "deceased"}, headers=o).status_code == 200
        return real(customer_id, actor)
    monkeypatch.setattr(svc, "resume_customer", owner_lands_first)
    r = api.post(f"/customers/{cid}/resume", headers=s)
    assert r.status_code == 403
    assert svc.db.one("SELECT 1 FROM audit WHERE action='owner_hold_resume_refused' AND detail LIKE '%race%'")


def test_staff_still_resumes_ordinary_pause(svc, clock, monkeypatch):
    api, hdr = _api(svc, clock, monkeypatch)
    cid = _cid(svc)
    svc.db.x("UPDATE customers SET paused_reason='distress' WHERE id=?", (cid,))
    assert api.post(f"/customers/{cid}/resume", headers=hdr("staff")).status_code == 200
    assert svc.db.one("SELECT paused_reason FROM customers WHERE id=?", (cid,))["paused_reason"] is None


@pytest.mark.parametrize("body", [
    "ת.ז שלי 012345678", "ת.ז 054777777", "IBAN IL62-0108-0000-0009-9999-999", "חשבון 0012-345-678901",
    "אסמכתא 0123456789", "קוד 01-2345678"])
def test_ids_and_bank_numbers_not_phones(body):
    assert C._phone_candidates(body) == set()


@pytest.mark.parametrize("body,phone", [
    ("רונית 054-7777777", "972547777777"), ("+972 54 777 7777", "972547777777"),
    ("00972-54-7777777", "972547777777"), ("משרד 03-5555555", "97235555555"),
    ("קווי 077-1234567", "972771234567"), ("(02) 6543210", "97226543210")])
def test_real_phones_still_detected(body, phone):
    assert phone in C._phone_candidates(body)
