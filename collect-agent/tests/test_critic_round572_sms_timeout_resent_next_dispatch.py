"""מבקר סבב 572 · UUUUUUUUUUUU 🟠 «גבי חיבורים» — timeout ב-SMS («ייתכן שנשלח») ⇒ הסבב הבא שולח שוב.

`Notifier` מתעד במפורש: «timeout ב-SMS ⇒ ייתכן שההודעה כן נשלחה … עדיף לפספס מאשר להציק פעמיים» ולכן לא עובר
לערוץ אחר. אבל `DryRunSender.send` הופך את זה ל-IntegrationError רגיל, ו-`dispatch` מטפל בו כמו כשל ודאי:
«ננסה בסבב הבא» ⇒ `status='approved'` ⇒ ה-dispatch הבא שולח את אותה תזכורת שוב (מפתח idempotency חדש —
`dryrun.<uuid>` אקראי לכל קריאה, כך שגם ספק שמכבד מפתח לא יזהה כפילות). לקוח בלי מייל: 019 קיבל את ה-SMS (רק
התשובה אבדה) ⇒ שתי תזכורות חוב באותו יום, בלי כרטיס לבעל העסק. בדיוק המקרה ש-`send_unknown` («נקטעה, ייתכן
שיצאה — לא תישלח שוב אוטומטית») נועד לו.

רכיב: app/service.py → `dispatch` (ענף `except IntegrationError` ⇒ שחרור ל-approved) ; app/channels.py →
`DryRunSender.send` (timeout לא מסומן כ«אולי נשלח»; מפתח אקראי לכל ניסיון). תיקון מוצע: timeout ⇒ `send_unknown`
+ כרטיס (כמו `_recover_stuck_sends`), או לפחות מפתח idempotency יציב לתזכורת.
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
    rid = api.post("/plan").json()["created"][0]
    api.post(f"/reminders/{rid}/approve")
    api.post("/dispatch")
    api.post("/dispatch")
    return calls, svc._reminder(rid)["status"]


def test_control_certain_failure_503_retries(svc, fake_gi):
    calls, st = _setup(svc, fake_gi, None)
    assert len(calls) == 2 and st == "sent_dry_run"      # 503 = לא נשלח ⇒ ניסיון חוזר תקין


@pytest.mark.xfail(strict=True, reason="UUUUUUUUUUUU: timeout («ייתכן שנשלח») ⇒ approved ⇒ נשלח שוב בסבב הבא")
def test_timeout_is_not_resent_automatically(svc, fake_gi):
    calls, st = _setup(svc, fake_gi, httpx.ReadTimeout)
    assert len(calls) == 1 and st == "send_unknown"
