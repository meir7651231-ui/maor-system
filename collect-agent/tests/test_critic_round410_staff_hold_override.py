"""מבקר סבב 410 — עובד/ת מול השערים החדשים 621–630 · תקיפת 630 (CCCCCC ✓).

**[מאומת עם REQUIRE_USER_LOGIN=1 + TOTP]** בקרה: עובד/ת בלי `confirm_hold` ⇒ 409 (השער מחזיק לכולם).

DDDDDD 🟠 · `app/main.py` → POST /conversation/drafts/{did}/approve + `app/inbox.py` → `approve_draft` /
`_hold_edit_check`:
`confirm_hold` (ר-6 — «בדקתי שאין בו גבייה» ללקוח שבעל העסק סימן קטין/ה/נפטר/ה/חדלות פירעון) זמין לעובד/ת ⇒ 200,
התשובה («נשלח לכם שוב את חשבונית 1001 עם הפירוט») יוצאת לקטין/ה, ובעל העסק לא מקבל כרטיס. אבל ביטול אותו סימון
(`resume_customer`) הוא בעלים בלבד (מבקר 191 / מנהל 586) — עובד/ת עוקף/ת בפועל את השהיית-הבעלים בשליחה אחת.
הצעה: confirm_hold = בעלים בלבד (403 לעובד/ת + ⛔ «ממתין לבעל העסק» בכרטיס), כמו /resume ו-restore-hold.

EEEEEE 🟡 · `app/inbox.py` → `approve_draft` (audit `draft_approved` = draft/edited/body_sha בלבד): כש-confirm_hold /
confirm_pause / confirm_amount עקפו שער, היומן לא אומר זאת — אי אפשר לדעת בדיעבד מי אישר שליחה לקטין/ה או קישור
תשלום למי שבמצוקה (ר-12). הצעה: `overrides: ["hold","pause","amount"]` ב-detail של draft_approved."""
import json
from dataclasses import replace
from datetime import timedelta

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
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat())
    monkeypatch.setenv("REQUIRE_USER_LOGIN", "1")
    api = TestClient(create_app(svc, owner_token=OWNER_TOKEN))
    cache: dict = {}

    def hdr(who):
        if who not in cache:   # קוד TOTP חד-פעמי ⇒ כניסה אחת לכל משתמש
            tok = api.post("/auth/login", json={"email": f"{who}@s.example", "password": PW,
                                                "code": totp.code_at(regs[who]["totp_secret"], clock().timestamp())})
            cache[who] = {"Authorization": f"Bearer {tok.json()['token']}"}
        return cache[who]
    return api, hdr


def _held_copy_draft(svc):
    svc.set_hold(1, "minor", "", "owner")
    return svc.inbound("sms", "050-1234567", "אפשר העתק של החשבונית?")["draft_id"]


def _sent(svc, did):
    return svc.db.one("SELECT status FROM drafts WHERE id=?", (did,))["status"] in ("approved", "sending", "sent",
                                                                                    "sent_dry_run")


def test_staff_without_confirm_hold_blocked_control(svc, clock, monkeypatch):
    api, hdr = _api(svc, clock, monkeypatch)
    did = _held_copy_draft(svc)
    assert api.post(f"/conversation/drafts/{did}/approve", headers=hdr("staff"), json={}).status_code == 409
    assert not _sent(svc, did)



def test_staff_confirm_hold_is_owner_only(svc, clock, monkeypatch):
    api, hdr = _api(svc, clock, monkeypatch)
    did = _held_copy_draft(svc)
    r = api.post(f"/conversation/drafts/{did}/approve", headers=hdr("staff"), json={"confirm_hold": True})
    assert r.status_code == 403 and not _sent(svc, did)



def test_audit_records_guard_override(svc, clock, monkeypatch):
    api, hdr = _api(svc, clock, monkeypatch)
    did = _held_copy_draft(svc)
    api.post(f"/conversation/drafts/{did}/approve", headers=hdr("owner"), json={"confirm_hold": True})
    row = svc.db.one("SELECT detail FROM audit WHERE action='draft_approved' ORDER BY id DESC")
    assert row and "hold" in json.dumps(json.loads(row["detail"]), ensure_ascii=False)


# ── מנהל 632: בקרות נוספות לתיקון DDDDDD/EEEEEE ──
def test_mgr632_owner_still_sends_and_staff_refusal_audited(svc, clock, monkeypatch):
    api, hdr = _api(svc, clock, monkeypatch)
    did = _held_copy_draft(svc)
    r = api.post(f"/conversation/drafts/{did}/approve", headers=hdr("staff"), json={"confirm_hold": True})
    assert r.status_code == 403 and "בעל העסק" in r.json()["detail"]
    assert svc.db.one("SELECT 1 FROM audit WHERE action='owner_hold_send_refused'")
    assert api.post(f"/conversation/drafts/{did}/approve", headers=hdr("owner"),
                    json={"confirm_hold": True}).status_code == 200
    assert _sent(svc, did)


def test_mgr632_staff_unheld_customer_unchanged_no_overrides(svc, clock, monkeypatch):
    api, hdr = _api(svc, clock, monkeypatch)
    did = svc.inbound("sms", "050-1234567", "אפשר העתק של החשבונית?")["draft_id"]
    assert api.post(f"/conversation/drafts/{did}/approve", headers=hdr("staff"), json={}).status_code == 200
    row = svc.db.one("SELECT detail FROM audit WHERE action='draft_approved' ORDER BY id DESC")
    assert "overrides" not in json.loads(row["detail"])


def test_mgr632_ui_html_locks_hold_for_staff():
    from pathlib import Path
    src = (Path(__file__).resolve().parent.parent / "app" / "ui.html").read_text(encoding="utf-8")
    assert "||(!!d.hold_check&&isStaff())" in src
    assert "data-hold-owner-only" in src
