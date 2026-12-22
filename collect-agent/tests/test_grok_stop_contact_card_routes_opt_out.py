"""הכרעת Grok 16.12 · משפט 15.12 §1–§2 (`team/legal-rulings-2026-12-15.md`).

(1) 🔴 פער שהמשפטית סימנה: עובד/ת שחרר/ה את השהיית «אל תפנו אליי» (`soft_no_contact`) ⇒ חזרה לשליחה בלי בקשת הלקוח.
    נסגר במנהל 816 (`OWNER_RESUME_ONLY`); כאן נעילה נוספת מקצה לקצה: עובד/ת 403 והשהיה נשארת, בעל העסק — 200.
    (מוטציה: הוצאת SOFT_NO_CONTACT מ-OWNER_RESUME_ONLY ⇒ נכשל.)
(2) כרטיס של בקשה מפורשת להפסיק פנייה מנותב ל-`owner_opt_out`: `route="owner_opt_out"` בתור (`/conversation/drafts`),
    הפעולה המומלצת ראשונה, וההסרה מהכרטיס — מלאה ושקטה (בלי SMS/מייל «אישור» ללקוח, §1). כרטיס רגיל / לקוח שכבר
    הוסר ⇒ בלי route. הכפתור בשני הממשקים מוצג כפעולה המומלצת.
"""
from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import totp
from app.inbox import OPT_OUT_ROUTE, OPT_OUT_ROUTE_ACTION
from app.main import create_app
from app.secretbox import generate_key
from app.users import Users
from tests.conftest import OWNER_TOKEN

PW = "correct-horse-battery-9"
PHONE = "050-1234567"
SOFT = "אני מעדיפה שלא תפנו אליי"


def _api(svc, clock, monkeypatch, text=SOFT):
    monkeypatch.setenv("COLLECT_MASTER_KEYS", f"k1:{generate_key()}")
    u = Users(svc.db, svc.clock)
    regs = {"owner": u.create("owner@s.example", "בעלים", PW), "staff": u.create("staff@s.example", "עובד", PW)}
    svc.sync()
    svc.inbound("sms", PHONE, text)
    monkeypatch.setenv("REQUIRE_USER_LOGIN", "1")
    api = TestClient(create_app(svc, owner_token=OWNER_TOKEN))

    cache: dict[str, dict] = {}

    def hdr(who):   # TOTP חד-פעמי ⇒ כניסה אחת לכל משתמש
        if who in cache:
            return cache[who]
        tok = api.post("/auth/login", json={"email": f"{who}@s.example", "password": PW,
                                            "code": totp.code_at(regs[who]["totp_secret"], clock().timestamp())})
        cache[who] = {"Authorization": f"Bearer {tok.json()['token']}"}
        return cache[who]
    return api, hdr


def _cust(svc):
    return svc.db.one("SELECT id, opted_out, paused_reason FROM customers WHERE phone=?", (PHONE,))


# ── (1) רק בעל העסק משחרר ──
def test_staff_resume_refused_pause_kept(svc, clock, monkeypatch):
    api, hdr = _api(svc, clock, monkeypatch)
    cid = _cust(svc)["id"]
    r = api.post(f"/customers/{cid}/resume", headers=hdr("staff"))
    assert r.status_code == 403, r.text
    assert _cust(svc)["paused_reason"] == "soft_no_contact"
    assert not svc.db.q("SELECT 1 FROM audit WHERE action='resume_customer'")


def test_control_owner_resume_allowed(svc, clock, monkeypatch):
    api, hdr = _api(svc, clock, monkeypatch)
    cid = _cust(svc)["id"]
    assert api.post(f"/customers/{cid}/resume", headers=hdr("owner")).status_code == 200
    assert not _cust(svc)["paused_reason"]


# ── (2) ניתוב הכרטיס ל-owner_opt_out ──
def _cards(api, hdr, who="staff"):
    r = api.get("/conversation/drafts", headers=hdr(who))
    assert r.status_code == 200, r.text
    return r.json()


def test_soft_no_contact_card_routes_to_owner_opt_out(svc, clock, monkeypatch):
    api, hdr = _api(svc, clock, monkeypatch)
    cards = _cards(api, hdr)
    assert cards and all(c.get("route") == OPT_OUT_ROUTE for c in cards), cards
    assert cards[0]["owner_actions"][0] == OPT_OUT_ROUTE_ACTION


@pytest.mark.parametrize("text", ["I'd rather not be contacted by you for now", "לא מעוניינת שתפנו אליי"])
def test_other_phrasings_route_too(svc, clock, monkeypatch, text):
    api, hdr = _api(svc, clock, monkeypatch, text)
    assert {c.get("route") for c in _cards(api, hdr)} == {OPT_OUT_ROUTE}


def test_route_leads_to_full_silent_opt_out(svc, clock, monkeypatch):
    api, hdr = _api(svc, clock, monkeypatch)
    cid = _cust(svc)["id"]
    out_before = svc.db.one("SELECT COUNT(*) n FROM messages WHERE direction='out'")["n"]
    assert api.post(f"/customers/{cid}/opt-out", headers=hdr("staff")).status_code == 200
    assert _cust(svc)["opted_out"] == 1
    assert svc.db.one("SELECT 1 FROM audit WHERE action='owner_opt_out'")
    assert not _cards(api, hdr)   # הכרטיס נסגר עם ההסרה
    assert svc.db.one("SELECT COUNT(*) n FROM messages WHERE direction='out'")["n"] == out_before   # בלי «אישור» ללקוח


@pytest.mark.parametrize("text", ["כמה אני חייבת בדיוק? יש לי שאלה על החשבונית", "אשלם עד יום חמישי"])
def test_control_other_cards_not_routed(svc, clock, monkeypatch, text):
    api, hdr = _api(svc, clock, monkeypatch, text)
    assert all(c.get("route") is None for c in _cards(api, hdr))


def test_control_already_opted_out_not_routed(svc, clock, monkeypatch):
    api, hdr = _api(svc, clock, monkeypatch)
    cid = _cust(svc)["id"]
    svc.db.x("UPDATE customers SET opted_out=1 WHERE id=?", (cid,))
    assert all(c.get("route") is None for c in _cards(api, hdr))


def test_both_uis_show_opt_out_as_recommended():
    root = Path(__file__).resolve().parent.parent
    ui = (root / "app" / "ui.html").read_text(encoding="utf-8")
    tsx = (root / "web" / "src" / "pages" / "Inbox.tsx").read_text(encoding="utf-8")
    assert 'd.route==="owner_opt_out"?"primary"' in ui and "הסרה (מומלץ" in ui
    assert "d.route === 'owner_opt_out' ? 'primary'" in tsx and "הסרה (מומלץ" in tsx


# ── (3) הכרעת Grok 17.12: גם כרטיסי /owner/inbox ──
def _system_card(svc, cid, intent="max_reminders"):
    svc.db.x("INSERT INTO messages(customer_id,direction,channel,body,intent,needs_owner,message_id,created_at) "
             "VALUES(?,'system','owner','נשלחו 3 תזכורות',?,1,?,?)",
             (cid, intent, f"t:{cid}:{intent}", "2026-12-17T10:00:00"))


def test_owner_inbox_card_of_stop_contact_customer_routes_to_opt_out(svc, clock, monkeypatch):
    api, hdr = _api(svc, clock, monkeypatch)
    cid = _cust(svc)["id"]
    _system_card(svc, cid)
    rows = [r for r in api.get("/owner/inbox", headers=hdr("staff")).json() if r["direction"] == "system"]
    assert rows and all(r.get("route") == OPT_OUT_ROUTE for r in rows), rows
    # ההסרה מהכרטיס ⇒ הלקוח/ה מוסר/ת, והכרטיס כבר לא מנותב (הוסר/ה)
    assert api.post(f"/customers/{cid}/opt-out", headers=hdr("staff")).status_code == 200
    rows = [r for r in api.get("/owner/inbox", headers=hdr("staff")).json() if r["customer_id"] == cid]
    assert all("route" not in r for r in rows), rows


def test_owner_inbox_control_other_customer_not_routed(svc, clock, monkeypatch):
    api, hdr = _api(svc, clock, monkeypatch, "כמה אני חייבת בדיוק? יש לי שאלה על החשבונית")
    _system_card(svc, _cust(svc)["id"])
    assert all("route" not in r for r in api.get("/owner/inbox", headers=hdr("staff")).json())
