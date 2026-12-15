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


def test_staff_cannot_resume_soft_no_contact(svc, clock, monkeypatch):
    """מנהל 815: ה-xfail נסגר — ההשהיה נרשמת `soft_no_contact`, והחידוש שלה לבעל העסק בלבד (OWNER_RESUME_ONLY)."""
    api, hdr = _api(svc, clock, monkeypatch)
    r = api.post("/customers/1/resume", headers=hdr("staff"))
    assert r.status_code == 403 and _reason(svc) == "soft_no_contact", (r.status_code, _reason(svc))
    assert "בעל העסק" in r.json()["detail"] and "קטין" not in r.json()["detail"]
    assert svc.db.one("SELECT 1 FROM audit WHERE action='owner_hold_resume_refused'")


def test_service_gate_refuses_staff_too(svc, clock, monkeypatch):
    """השער גם בשירות (כמו 586): מסלול שעוקף את main לא משחרר בשם עובד/ת."""
    from app.service import OwnerOnly
    _api(svc, clock, monkeypatch)
    with pytest.raises(OwnerOnly):
        svc.resume_customer(1, "user:2")
    assert _reason(svc) == "soft_no_contact"


@pytest.mark.parametrize("later", ["שילמתי אתמול בהעברה", "אשלם ביום חמישי"])
def test_soft_reason_does_not_replace_it(svc, clock, monkeypatch, later):
    """«שילמתי» / «אשלם בחמישי» אחרי הבקשה לא מחליפים את הסיבה ⇒ אין שחרור אוטומטי במועד ההבטחה ואין חידוש של עובד/ת."""
    api, hdr = _api(svc, clock, monkeypatch)
    svc.inbound("sms", "050-1234567", later)
    assert _reason(svc) == "soft_no_contact"
    assert api.post("/customers/1/resume", headers=hdr("staff")).status_code == 403


def test_both_uis_lock_and_label_it():
    import re
    from pathlib import Path

    from app.policy import OWNER_RESUME_ONLY
    root = Path(__file__).resolve().parents[1]
    roles = (root / "web/src/lib/roles.ts").read_text("utf-8")
    ui = (root / "app/ui.html").read_text("utf-8")
    dash = (root / "web/src/pages/Dashboard.tsx").read_text("utf-8")
    assert "OWNER_RESUME_ONLY = [...OWNER_HOLDS, 'soft_no_contact']" in roles
    assert re.search(r"resumeLocked = .*isOwnerResumeOnly\(paused\)", roles)
    assert 'OWNER_RESUME_ONLY=new Set([...OWNER_HOLDS,"soft_no_contact"])' in ui
    assert "OWNER_RESUME_ONLY.has(" in ui
    assert "soft_no_contact:" in ui and "soft_no_contact:" in dash
    assert set(OWNER_RESUME_ONLY) == {"minor", "deceased", "insolvency", "soft_no_contact"}


def test_control_owner_can_resume(svc, clock, monkeypatch):
    api, hdr = _api(svc, clock, monkeypatch)
    assert api.post("/customers/1/resume", headers=hdr("owner")).status_code == 200
    assert not _reason(svc)
