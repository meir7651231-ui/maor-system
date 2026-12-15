"""מבקר סבב 588 · KKKKKKKKKKKKK 🟡 «גבי חיבורים» — תקיפת 5eea06e2 (572): timeout בשליחת **תשובה מאושרת** = «לא נשלחה».

התיקון של 572 לימד את `dispatch` (תזכורות) ש-`e.maybe_sent` (timeout אצל הספק — רק התשובה אבדה) ⇒ send_unknown +
כרטיס «ייתכן שיצאה — לא תישלח שוב אוטומטית». אבל מסלול התשובות (`app/inbox.py → _try_send`) לא קורא את הדגל:
timeout ⇒ `_log_out_abort` (שורת ה«בדרך» נמחקת — העקבה שההודעה נמסרה לספק אובדת) ⇒ הטיוטה `rejected` +
`system:send_error` ⇒ כרטיס «הטיוטה לא נשלחה: … ReadTimeout» + «🔁 שלח שוב». מקצה לקצה (אומת): SMS «אפשר לשלם (1,200 ₪)
בקישור…» נמסר ל-019 ותם ב-ReadTimeout ⇒ בעל העסק קורא «לא נשלחה», לוחץ «שלח שוב» ⇒ קריאה שנייה לספק ⇒ הלקוח מקבל את
קישור התשלום פעמיים (ואם 019 כן שלח — בעל העסק מאמין שלא).
ביקורת: 503 (כשל ודאי) ⇒ «לא נשלחה» + «שלח שוב» הוא הנכון; ותזכורת עם timeout ⇒ send_unknown (572 תוקן).
רכיב: app/inbox.py → `_try_send` (ענף ה-except: `getattr(e, "maybe_sent")` ⇒ send_unknown + `_send_cut_card`
«ייתכן שיצאה», בלי `_log_out_abort` ובלי RESEND_HINT; `resend_block_reason` חוסם).
"""
import httpx
import pytest
from fastapi.testclient import TestClient

from app.channels import DryRunSender
from app.integrations.email import SmtpEmail
from app.integrations.sms import Sms019
from app.main import create_app
from tests.conftest import AUTH, OWNER_TOKEN


def _setup(svc, fake_gi, first_exc):
    for d in fake_gi.docs:
        if isinstance(d.get("client"), dict):
            d["client"]["emails"] = []
    calls = []

    def h(req):
        calls.append(req)
        if len(calls) == 1 and first_exc is not None:
            raise first_exc("x", request=req)
        if len(calls) == 1:
            return httpx.Response(503)
        return httpx.Response(200, json={"status": 0, "shipment_id": f"s{len(calls)}"})
    svc.sender = DryRunSender(sms=[Sms019("u", "t", "Gabi", transport=httpx.MockTransport(h))],
                              email=SmtpEmail("smtp.gabi.example", 587, "", "", "owner@example.com"),
                              allow_mock_transport=True)
    api = TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)
    api.post("/sync")
    did = svc.inbound("sms", "050-1234567", "איך משלמים?")["draft_id"]
    api.post(f"/conversation/drafts/{did}/approve")
    return api, did, calls


def _status(svc, did):
    return tuple(svc.db.one("SELECT status, decided_by FROM drafts WHERE id=?", (did,)))


def test_control_503_is_not_sent_and_resend_sends_once(svc, fake_gi):
    api, did, calls = _setup(svc, fake_gi, None)
    assert _status(svc, did) == ("rejected", "system:send_error")
    api.post(f"/conversation/drafts/{did}/approve")
    assert len(calls) == 2 and _status(svc, did)[0] == "sent_dry_run"


@pytest.mark.xfail(strict=True, reason="KKKKKKKKKKKKK: timeout בתשובה ⇒ «לא נשלחה» + שלח-שוב (לא send_unknown)")
def test_timeout_draft_marked_maybe_sent(svc, fake_gi):
    _api, did, calls = _setup(svc, fake_gi, httpx.ReadTimeout)
    assert len(calls) == 1
    assert _status(svc, did)[0] == "send_unknown", _status(svc, did)


@pytest.mark.xfail(strict=True, reason="KKKKKKKKKKKKK: «שלח שוב» אחרי timeout ⇒ קישור התשלום יוצא פעם שנייה")
def test_timeout_draft_resend_does_not_call_provider_again(svc, fake_gi):
    api, did, calls = _setup(svc, fake_gi, httpx.ReadTimeout)
    api.post(f"/conversation/drafts/{did}/approve")
    assert len(calls) == 1, len(calls)
