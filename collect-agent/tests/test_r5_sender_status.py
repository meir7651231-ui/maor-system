"""R5/H3 · `sender_status` — מקור הסטטוס של שם השולח למסך (מפרט: team/spec-sms-sender-status.md).

verified / pending / failed, נגזר בשרת בלבד (העיצוב לא מחשב):
  pending  — השם לא אומת (או ריק) ⇒ אין SMS.
  failed   — השם סומן מאומת, אבל ספק ה-SMS דחה את **השם הזה**. חוסם SMS כמו pending (הכרעת Grok 28.12).
             דחייה מסוג אחר (יתרה/הרשאה) ⇒ לא «נכשל» של השם (זה כרטיס השבתת ה-SMS הקיים).
  verified — מאומת ולא נדחה; סימון מחדש (או SMS שיצא) ⇒ חוזר ל-verified, וה-SMS חוזרים.
MockTransport ל-019 ול-InforU (פורמט התשובה של המתאמים); שום רשת, שום הרשמה."""
from __future__ import annotations

import httpx
import pytest
from fastapi.testclient import TestClient

from app.channels import DryRunSender
from app.integrations.sms import InforUSms, Sms019, sms_account_error, sms_sender_error
from app.main import create_app
from tests.conftest import AUTH, OWNER_TOKEN
from tests.test_legal_stop_blocks_all_channels import Net

pytestmark = pytest.mark.sender_unverified

OK_019 = "<sms><status>0</status><message>ok</message><shipment_id>s-1</shipment_id></sms>"


class Prov:
    def __init__(self):
        self.err = None          # None ⇒ הצלחה; אחרת הודעת השגיאה ששני הספקים מחזירים
        self.hits = 0
        self.net = Net()         # המייל: SMTP מוק של סוויטת legal-stop
        self.net.ok()

    def _h(self, name):
        def h(req):
            self.hits += 1
            if self.err is None:
                return httpx.Response(200, text=OK_019) if name == "019" else \
                    httpx.Response(200, json={"StatusId": 1})
            if name == "019":
                return httpx.Response(200, text=f"<sms><status>4</status><message>{self.err}</message></sms>")
            return httpx.Response(200, json={"StatusId": -2, "StatusDescription": self.err})
        return httpx.MockTransport(h)

    def sender(self):
        return DryRunSender(sms=[Sms019("u", "t", "StudioMeir", transport=self._h("019")),
                                 InforUSms("u", "t", "StudioMeir", transport=self._h("inforu"))],
                            email=self.net.sender().email, allow_mock_transport=True)


@pytest.fixture
def env(svc, fake_gi):
    fake_gi.docs[:] = [d for d in fake_gi.docs if d["id"] == "doc1"]
    fake_gi.docs[0]["client"]["emails"] = []          # SMS בלבד ⇒ כל תזכורת עוברת בספקי ה-SMS
    p = Prov()
    svc.sender = p.sender()
    svc._custom_sender = True
    svc.mark_sender_verified("StudioMeir")
    api = TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)
    assert api.post("/sync").status_code == 200
    return svc, api, p


def _send_one(svc, api):
    rid, = api.post("/plan").json()["created"]
    assert api.post(f"/reminders/{rid}/approve").status_code == 200
    api.post("/dispatch")
    return rid


def _views(svc, api):
    return (svc.sender_status(), svc.settings_view()["business"]["sms_sender_status"],
            api.get("/settings").json()["sms"]["sender_status"])


@pytest.mark.parametrize("msg,sender", [("Sender not approved", True), ("invalid originator", True),
                                        ("שם השולח אינו מאושר", True), ("unapproved source", True),
                                        ("no credit left", False), ("Unauthorized", False), ("יתרה לא מספיקה", False)])
def test_sender_error_is_subset_of_account_error(msg, sender):
    assert sms_sender_error(msg) is sender
    assert sms_account_error(msg)              # כל דחיית שם = גם תקלת חשבון (הכרטיס הקיים ממשיך לעבוד)


def test_pending_when_not_verified(env):
    svc, api, _ = env
    svc.mark_sender_verified(None)
    assert _views(svc, api) == ("pending", "pending", "pending")


def test_pending_when_name_empty(env):
    svc, api, _ = env
    svc.s = svc.s.__class__(**{**svc.s.__dict__, "sms_sender_id": "", "sms_sender_verified": ""})
    assert svc.sender_status() == "pending"


def test_verified(env):
    svc, api, _ = env
    assert _views(svc, api) == ("verified", "verified", "verified")


def test_failed_when_provider_rejects_sender(env):
    svc, api, p = env
    p.err = "Sender not approved"
    _send_one(svc, api)
    assert p.hits >= 2                                  # נוסו שני הספקים
    assert _views(svc, api) == ("failed", "failed", "failed")


def test_other_account_error_is_not_sender_failure(env):
    svc, api, p = env
    p.err = "no credit left"
    _send_one(svc, api)
    assert svc.sms_outage()["account"] is True          # כרטיס ההשבתה הקיים — כן
    assert svc.sender_status() == "verified"            # שם השולח — לא «נכשל»


def test_failed_blocks_sms_like_pending(env, clock):
    """הכרעת Grok/בעלים 28.12: failed חוסם SMS כמו pending — בשער, בבנייה, ובכרטיס לבעלים."""
    svc, api, p = env
    p.err = "Sender not approved"
    _send_one(svc, api)
    assert svc.sender_status() == "failed" and not svc.sms_sender_ok()
    hits = p.hits
    cust = svc.db.one("SELECT * FROM customers LIMIT 1")
    assert svc.gate(cust, "sms", "0521234567") == "sms_sender_unverified"
    clock.now = clock.now.replace(hour=clock.now.hour + 1)
    api.post("/dispatch")
    api.post("/plan")
    assert p.hits == hits                               # אין עוד ניסיון SMS בשם שנדחה
    held = svc.db.q("SELECT block_reason FROM reminders WHERE status='pending_approval'")
    assert held and all(r["block_reason"] == "sms_sender_unverified" for r in held)   # בלי מייל ⇒ ממתין
    card = svc.db.one("SELECT body, message_id FROM messages WHERE intent='sms_sender_unverified' AND needs_owner=1")
    assert card and card["message_id"].endswith(":failed") and "נדחה" in card["body"]
    assert "019" not in card["body"] and "inforu" not in card["body"].lower()


def test_failed_falls_back_to_email(env, fake_gi, clock):
    """failed + ללקוח מייל תקין ⇒ התזכורת נבנית מחדש לאישור כמייל (כמו pending), ואחרי אישור יוצאת במייל בלבד."""
    svc, api, p = env
    p.err = "Sender not approved"
    rid = _send_one(svc, api)
    fake_gi.docs[0]["client"]["emails"] = ["dana@example.com"]
    api.post("/sync")
    clock.now = clock.now.replace(hour=clock.now.hour + 1)
    hits = p.hits
    api.post("/dispatch")
    r = svc._reminder(rid)
    assert (r["status"], r["block_reason"]) == ("pending_approval", "sms_sender_unverified_email")
    assert api.post(f"/reminders/{rid}/approve").status_code == 200
    api.post("/dispatch")
    out = [m["channel"] for m in svc.db.q("SELECT channel FROM messages WHERE direction='out'")]
    assert out == ["email"] and p.hits == hits          # מייל יצא, אפס ניסיונות SMS בשם שנדחה


def test_failed_to_verified_restores_sms(env, clock):
    """failed ⇒ סימון אימות מחדש (השם תוקן אצל הספק) ⇒ verified, ההמתנות נבנות מחדש עם SMS, ה-SMS יוצא."""
    svc, api, p = env
    p.err = "Sender not approved"
    _send_one(svc, api)
    clock.now = clock.now.replace(hour=clock.now.hour + 1)
    api.post("/plan")
    p.err = None
    svc.mark_sender_verified("StudioMeir")
    assert svc.sender_status() == "verified"
    assert not svc.db.one("SELECT 1 FROM messages WHERE intent='sms_sender_unverified' AND needs_owner=1")
    clock.now = clock.now.replace(hour=clock.now.hour + 1)
    created = api.post("/plan").json()["created"]
    rid = created[0] if created else svc.db.one(
        "SELECT id FROM reminders WHERE status IN ('pending_approval','approved') ORDER BY id DESC")["id"]
    if svc._reminder(rid)["status"] == "pending_approval":
        assert api.post(f"/reminders/{rid}/approve").status_code == 200
    hits = p.hits
    api.post("/dispatch")
    assert p.hits > hits and svc._reminder(rid)["status"] == "sent_dry_run"
    assert svc.sender_status() == "verified"


def test_successful_sms_clears_rejection_flag(env):
    """SMS שהספק קיבל בשם הנוכחי מנקה את דגל הדחייה (נתיב שאינו עובר בשער — למשל השם אומת בינתיים)."""
    svc, api, p = env
    svc._note_sender_rejected()
    assert svc.sender_status() == "failed"
    from app.channels import Message
    svc._log_out(None, Message(channel="sms", to="0521234567", body="x"), "m-1", svc.clock())
    assert svc.sender_status() == "verified"


def test_rejection_of_old_name_does_not_fail_new_name(env):
    svc, api, p = env
    svc._note_sender_rejected()
    svc.s = svc.s.__class__(**{**svc.s.__dict__, "sms_sender_id": "OtherName", "sms_sender_verified": "OtherName"})
    assert svc.sender_status() == "verified"


def test_reverify_clears_failed(env, clock):
    svc, api, p = env
    p.err = "Sender not approved"
    _send_one(svc, api)
    clock.now = clock.now.replace(hour=clock.now.hour + 1)
    svc.mark_sender_verified("StudioMeir")              # השם תוקן אצל הספק וסומן מחדש
    assert svc.sender_status() == "verified"


def test_status_has_no_provider_names(env):
    svc, api, p = env
    p.err = "Sender not approved"
    _send_one(svc, api)
    assert svc.sender_status() in ("verified", "pending", "failed")   # ערך סגור — אין טקסט ספק בשדה


def test_failed_counts_in_sms_waiting(env):
    """failed חוסם כמו pending ⇒ גם `sms_waiting` (§37ג) סופר את החשבוניות שאין להן מייל."""
    svc, api, p = env
    assert svc.contact_coverage()["sms_waiting"] == 0
    svc._note_sender_rejected()
    assert svc.contact_coverage()["sms_waiting"] == 1


def test_golive_blocks_failed(env, tmp_path):
    """שער המעבר: failed חוסם כמו pending (חוסם מקטגוריית 019, בלי שם ספק במסך — זה כלי תפעול פנימי)."""
    from app import golive
    svc, api, p = env
    base = [b for b in golive.real_send_blockers(svc.s) if "שם השולח" in b]
    assert base == []
    rej = [b for b in golive.real_send_blockers(svc.s, sender_rejected=True) if "שם השולח" in b]
    assert len(rej) == 1 and "דחה" in rej[0] and golive.blocker_owner(rej[0])[0] != "לא מסווג"
    db = tmp_path / "g.sqlite3"
    import sqlite3
    with sqlite3.connect(db) as c:
        c.execute("CREATE TABLE business_settings(key TEXT PRIMARY KEY, value TEXT, updated_at TEXT)")
        c.execute("INSERT INTO business_settings VALUES('sms_sender_rejected', ?, '')",
                  ('{"name": "%s"}' % svc.s.sms_sender_id,))
    s2 = svc.s.__class__(**{**svc.s.__dict__, "db_path": str(db)})
    assert golive.sender_rejected_in_db(s2) is True
    s3 = s2.__class__(**{**s2.__dict__, "sms_sender_id": "Other", "sms_sender_verified": "Other"})
    assert golive.sender_rejected_in_db(s3) is False
    assert golive.sender_rejected_in_db(svc.s.__class__(**{**svc.s.__dict__, "db_path": str(tmp_path / "x")})) is False
