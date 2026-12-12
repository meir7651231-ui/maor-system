"""מנהל 790 (ה«הבא» של 789 ל-backend): `POST /team/{uid}/role` עם תפקיד שהשרת לא מכיר החזיר
«role: owner / staff» — אנגלית גולמית במסך «צוות ותפקידים». עכשיו משפט עברי עם שני הערכים שמתקבלים.
הקוד (422) והתנהגות התפקידים עצמם לא השתנו.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import totp
from app.main import create_app
from app.secretbox import generate_key
from app.users import Users
from tests.conftest import OWNER_TOKEN

PW = "correct-horse-battery-9"


def _api(svc, clock, monkeypatch):
    monkeypatch.setenv("COLLECT_MASTER_KEYS", f"k1:{generate_key()}")
    u = Users(svc.db, svc.clock)
    regs = {"owner": u.create("owner@s.example", "בעלים", PW), "staff": u.create("staff@s.example", "עובד", PW)}
    svc.sync()
    monkeypatch.setenv("REQUIRE_USER_LOGIN", "1")
    api = TestClient(create_app(svc, owner_token=OWNER_TOKEN))

    def hdr(who):
        tok = api.post("/auth/login", json={"email": f"{who}@s.example", "password": PW,
                                            "code": totp.code_at(regs[who]["totp_secret"], clock().timestamp())})
        return {"Authorization": f"Bearer {tok.json()['token']}"}
    return api, hdr


def _uid(api, o, email):
    return [m for m in api.get("/team", headers=o).json()["users"] if m["email"] == email][0]["id"]


@pytest.mark.parametrize("body", [
    {"role": "admin"}, {"role": "Owner"}, {"role": "בעל העסק"}, {"role": ""}, {"role": None},
    {"role": 1}, {"role": ["owner"]}, {}, [], "owner",
])
def test_unknown_role_message_is_hebrew(svc, clock, monkeypatch, body):
    api, hdr = _api(svc, clock, monkeypatch)
    o = hdr("owner")
    sid = _uid(api, o, "staff@s.example")
    r = api.post(f"/team/{sid}/role", json=body, headers=o)
    assert r.status_code == 422
    d = r.json()["detail"]
    assert isinstance(d, str)
    assert "תפקיד לא מוכר" in d and "«בעל העסק»" in d and "«עובד»" in d
    # שני הערכים שהשרת מקבל עדיין כתובים, למי שקורא ל-API ישירות
    assert "owner" in d and "staff" in d
    assert not d.startswith("role:")
    # שום דבר לא השתנה אצל העובד
    assert [m for m in api.get("/team", headers=o).json()["users"] if m["id"] == sid][0]["role"] == "staff"


def test_valid_roles_still_work(svc, clock, monkeypatch):
    api, hdr = _api(svc, clock, monkeypatch)
    o = hdr("owner")
    sid = _uid(api, o, "staff@s.example")
    r = api.post(f"/team/{sid}/role", json={"role": "owner"}, headers=o)
    assert r.status_code == 200
    assert [m for m in r.json()["users"] if m["id"] == sid][0]["role"] == "owner"
    r = api.post(f"/team/{sid}/role", json={"role": "staff"}, headers=o)
    assert r.status_code == 200
    assert [m for m in r.json()["users"] if m["id"] == sid][0]["role"] == "staff"


def test_other_422_of_the_endpoint_untouched(svc, clock, monkeypatch):
    """הורדת הבעלים היחיד עדיין נדחית בנוסח שלה — לא בהודעת «תפקיד לא מוכר»."""
    api, hdr = _api(svc, clock, monkeypatch)
    o = hdr("owner")
    r = api.post(f"/team/{_uid(api, o, 'owner@s.example')}/role", json={"role": "staff"}, headers=o)
    assert r.status_code == 422 and "תפקיד לא מוכר" not in r.json()["detail"]


def test_staff_still_gets_403_before_validation(svc, clock, monkeypatch):
    api, hdr = _api(svc, clock, monkeypatch)
    o, s = hdr("owner"), hdr("staff")
    r = api.post(f"/team/{_uid(api, o, 'staff@s.example')}/role", json={"role": "admin"}, headers=s)
    assert r.status_code == 403


def test_source_guard_no_raw_english_role_message():
    src = (Path(__file__).resolve().parents[1] / "app" / "main.py").read_text(encoding="utf-8")
    assert '"role: owner / staff"' not in src
    assert re.search(r'HTTPException\(422, "תפקיד לא מוכר', src)
