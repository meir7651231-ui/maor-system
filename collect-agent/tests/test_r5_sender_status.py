"""R5/H3 · `sender_status` — מקור הסטטוס של שם השולח למסך (מפרט: team/spec-sms-sender-status.md).

verified / pending / failed, נגזר בשרת בלבד (העיצוב לא מחשב):
  pending  — השם לא אומת (או ריק) ⇒ אין SMS.
  failed   — השם סומן מאומת, אבל ספק ה-SMS דחה את **שם השולח** אחרי הסימון ואחרי ה-SMS האחרון שיצא.
             דחייה מסוג אחר (יתרה/הרשאה) ⇒ לא «נכשל» של השם (זה כרטיס השבתת ה-SMS הקיים).
  verified — מאומת בלי דחייה כזו; SMS שיצא / סימון מחדש ⇒ חוזר ל-verified.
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
                            email=Net().sender().email, allow_mock_transport=True)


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


def test_successful_sms_clears_failed(env, clock):
    svc, api, p = env
    p.err = "Sender not approved"
    rid = _send_one(svc, api)
    assert svc.sender_status() == "failed"
    p.err = None
    clock.now = clock.now.replace(hour=clock.now.hour + 1)
    api.post("/dispatch")                               # אותה תזכורת (approved) נשלחת שוב בהצלחה
    assert svc._reminder(rid)["status"] == "sent_dry_run"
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
