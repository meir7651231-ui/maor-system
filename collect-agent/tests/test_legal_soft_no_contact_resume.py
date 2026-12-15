"""משפט 15.12 · «אל תפנו אליי» בניסוח מסויג (de8f7996 — השהיה + כרטיס) ⇒ ההשהיה לא משתחררת בידי עובד/ת.

פסיקה: `team/legal-rulings-2026-12-15.md` §2. §30א(ד): סירוב אפשר למסור «בכל דרך», והמילה «מעדיפה» לא הופכת
אותו להסכמה. ההשהיה של המנוע מאושרת, אבל חידוש תזכורות אחריה = רק בעל העסק (כמו OWNER_HOLDS / inherited_optout).
עובד/ת שמשחרר/ת = חזרה לשליחה בלי בקשת הלקוח — בדיוק מה שאסור."""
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
    svc.inbound("sms", "050-1234567", "אני מעדיפה שלא תפנו אליי")
    monkeypatch.setenv("REQUIRE_USER_LOGIN", "1")
    api = TestClient(create_app(svc, owner_token=OWNER_TOKEN))

    def hdr(who):
        tok = api.post("/auth/login", json={"email": f"{who}@s.example", "password": PW,
                                            "code": totp.code_at(regs[who]["totp_secret"], clock().timestamp())})
        return {"Authorization": f"Bearer {tok.json()['token']}"}
    return api, hdr


def _reason(svc):
    return svc.db.one("SELECT paused_reason FROM customers WHERE id=1")["paused_reason"]


def test_soft_no_contact_is_paused(svc, clock, monkeypatch):
    _api(svc, clock, monkeypatch)
    assert _reason(svc)


@pytest.mark.xfail(strict=True, reason="משפט 15.12 §2: עובד/ת משחרר/ת השהיית «אל תפנו אליי» מסויגת — ממתין למנוע/בקאנד")
def test_staff_cannot_resume_soft_no_contact(svc, clock, monkeypatch):
    api, hdr = _api(svc, clock, monkeypatch)
    r = api.post("/customers/1/resume", headers=hdr("staff"))
    assert r.status_code == 403 and _reason(svc), (r.status_code, _reason(svc))


def test_control_owner_can_resume(svc, clock, monkeypatch):
    api, hdr = _api(svc, clock, monkeypatch)
    assert api.post("/customers/1/resume", headers=hdr("owner")).status_code == 200
    assert not _reason(svc)
