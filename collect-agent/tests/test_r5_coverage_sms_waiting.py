"""R5/H3 × R4: `contact_coverage().sms_waiting` — חשבוניות עם נייד שלא יקבלו כלום עד אימות שם השולח.

אחרי 33af809a, כל עוד השם לא אומת, לקוח עם נייד ובלי מסלול מייל ממתין, אבל הכיסוי הציג אותו ב-«X עם נייד» כאילו
ייצא SMS. `sms_waiting` (תוסף; שאר המפתחות ביט-זהים) = מתוך `sms`: SMS בערוצים, השם לא אומת, ואין מסלול מייל
(ערוץ מייל + מייל תקין + Reply-To, כמו `email_on` בבניית התזכורת). ננעל: המספר = מספר התזכורות שממתינות בפועל."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.service import SENDER_UNVERIFIED
from tests.conftest import AUTH, OWNER_TOKEN, gi_doc

pytestmark = pytest.mark.sender_unverified


@pytest.fixture
def api(svc, fake_gi):
    # 1 נייד+מייל · 2 נייד בלי מייל · 3 קווי+מייל · 4 נייד בלי מייל (לקוח נוסף)
    docs = [gi_doc(1), gi_doc(2, phone="052-7654321", name="יוסי לוי"),
            gi_doc(3, phone="03-5555555", name="רות"), gi_doc(4, phone="054-1111111", name="משה")]
    docs[1]["client"]["emails"] = []
    docs[3]["client"]["emails"] = []
    fake_gi.docs[:] = docs
    svc.mark_sender_verified("StudioMeir")
    a = TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)
    assert a.post("/sync").status_code == 200
    return a


def test_verified_nothing_waits(svc, api):
    assert api.get("/contact-coverage").json() == {"invoices": 4, "sms": 3, "email_only": 1, "none": 0,
                                                   "sms_waiting": 0}


def test_unverified_counts_mobile_without_email(svc, api):
    svc.mark_sender_verified(None)
    got = api.get("/contact-coverage").json()
    assert got == {"invoices": 4, "sms": 3, "email_only": 1, "none": 0, "sms_waiting": 2}
    assert got == svc.contact_coverage()


def test_sms_waiting_matches_held_reminders(svc, api):
    """המספר שבעל העסק רואה = מספר התזכורות שבאמת ממתינות לאימות."""
    svc.mark_sender_verified(None)
    api.post("/plan")
    held = svc.db.one("SELECT COUNT(*) n FROM reminders WHERE block_reason=?", (SENDER_UNVERIFIED,))["n"]
    assert held == svc.contact_coverage()["sms_waiting"] == 2


def test_no_reply_to_means_email_route_closed(svc, api):
    svc.mark_sender_verified(None)
    svc.s = svc.s.__class__(**{**svc.s.__dict__, "email_reply_to": ""})
    assert svc.contact_coverage()["sms_waiting"] == 3        # גם הלקוח עם מייל ממתין (אין Reply-To)


def test_sms_not_a_channel_nothing_waits(svc, api):
    svc.mark_sender_verified(None)
    svc.s = svc.s.__class__(**{**svc.s.__dict__, "channels": ("email",)})
    assert svc.contact_coverage()["sms_waiting"] == 0        # לא מתכוונים לשלוח SMS בכלל


def test_verify_clears_waiting(svc, api):
    svc.mark_sender_verified(None)
    assert svc.contact_coverage()["sms_waiting"] == 2
    svc.mark_sender_verified("StudioMeir")
    assert svc.contact_coverage()["sms_waiting"] == 0
