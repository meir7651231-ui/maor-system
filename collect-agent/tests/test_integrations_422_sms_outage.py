"""מבקר סבב 422 · DDDDDDD (בעלות: גבי חיבורים, הכרעת ראש צוות): השבתה של שני ספקי ה-SMS (019 + InforU) למשך 30 שעות לא
הגיעה לבעל העסק. כל שליחה נכשלה, נרשם `send_failed` ב-audit וננסה בסבב הבא — ובעל העסק לא ידע.

דרישה: כששני הספקים נכשלים מעבר לסף (שעה) ⇒ התראה בערוץ שאינו SMS: מייל לבעל העסק + כרטיס/באנר בדשבורד
(`/dashboard.sms_outage`), פעם אחת להשבתה; SMS שיוצא בהצלחה ⇒ הכרטיס יורד. דחייה של נמען (לא retryable) לא נספרת.
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from app.channels import DryRunSender, Message
from app.demo import build_demo_service
from app.integrations.base import IntegrationError
from app.integrations.email import SmtpEmail
from app.integrations.sms import InforUSms, Sms019
from app.main import create_app
from tests.conftest import AUTH, OWNER_TOKEN

OK_019 = "<sms><status>0</status><message>ok</message><shipment_id>s-9</shipment_id></sms>"


def _sender(code019=503, code_inforu=503, ok=False):
    def t019(_r):
        return httpx.Response(200, text=OK_019) if ok else httpx.Response(code019)

    def tinf(_r):
        return httpx.Response(code_inforu)
    return DryRunSender(
        sms=[Sms019("u", "t", "Gabi", transport=httpx.MockTransport(t019)),
             InforUSms("u", "t", "Gabi", transport=httpx.MockTransport(tinf))],
        email=SmtpEmail("smtp.gabi.example", 587, "", "", "owner@example.com"),
        allow_mock_transport=True)


@pytest.fixture
def down():
    svc, _, clock = build_demo_service()
    svc.sync()
    svc.sender = _sender()                       # 019 = 503 · InforU = 503 ⇒ השבתה מלאה
    for rid in svc.plan():
        try:
            svc.approve(rid)
        except ValueError:
            pass
    return svc, clock


def _cards(svc):
    return svc.db.q("SELECT * FROM messages WHERE intent='sms_outage'")


def _owner_mails(svc):
    return [m for m in svc.sender.sent if m.get("audience") == "owner" and m["channel"] == "email"
            and "SMS" in (m.get("subject") or "")]


def test_flag_only_for_provider_wide_failure():
    with pytest.raises(IntegrationError) as e:
        _sender().send(Message("sms", "972500000001", "x"))
    assert e.value.sms_provider_outage is True
    with pytest.raises(IntegrationError) as e:                       # 400 = דחיית נמען/בקשה, לא השבתה
        _sender(code019=400).send(Message("sms", "972500000001", "x"))
    assert e.value.sms_provider_outage is False


def test_under_threshold_no_alert(down):
    svc, clock = down
    svc.dispatch()
    assert svc.db.one("SELECT COUNT(*) n FROM audit WHERE action='sms_providers_failed'")["n"] >= 1
    clock.now += timedelta(minutes=59)
    svc.dispatch()
    assert _cards(svc) == [] and _owner_mails(svc) == []
    assert svc.dashboard()["sms_outage"] is None


def test_over_an_hour_card_email_and_banner_once(down):
    svc, clock = down
    svc.dispatch()
    clock.now += timedelta(minutes=61)
    svc.dispatch()
    cards = _cards(svc)
    assert len(cards) == 1 and cards[0]["needs_owner"] == 1 and cards[0]["channel"] == "owner"
    # הכרעת ראש צוות 8.12: בלי שמות ספקים לבעל העסק — «ספק ה-SMS» + «ערוץ הגיבוי»
    assert "ספק ה-SMS" in cards[0]["body"] and "ערוץ הגיבוי" in cards[0]["body"]
    assert "019" not in cards[0]["body"] and "inforu" not in cards[0]["body"].lower()
    mails = _owner_mails(svc)
    assert len(mails) == 1 and mails[0]["to"] == svc.s.email_reply_to   # ערוץ שאינו SMS
    o = svc.dashboard()["sms_outage"]
    assert o and o["over_threshold"] and o["alerted"] and o["hours"] >= 1
    # 30 שעות (הממצא): עדיין כרטיס אחד ומייל אחד; הבאנר מראה את המשך
    for _ in range(30):
        clock.now += timedelta(hours=1)
        svc.dispatch()
    assert len(_cards(svc)) == 1 and len(_owner_mails(svc)) == 1
    assert svc.dashboard()["sms_outage"]["hours"] >= 30


def test_banner_in_api_both_views(down):
    svc, clock = down
    svc.dispatch()
    clock.now += timedelta(hours=2)
    svc.dispatch()
    api = TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)
    for view in ("", "?view=list"):
        o = api.get("/dashboard" + view).json()["sms_outage"]
        assert o and o["alerted"] is True and o["failures"] >= 1
    assert any(m["intent"] == "sms_outage" for m in api.get("/owner/inbox").json())


def test_recovery_clears_card_and_banner(down):
    svc, clock = down
    svc.dispatch()
    clock.now += timedelta(hours=2)
    svc.dispatch()
    assert _cards(svc)[0]["needs_owner"] == 1
    svc.sender = _sender(ok=True)                                     # הספק חזר
    clock.now += timedelta(hours=1)
    cid = svc.db.one("SELECT customer_id FROM invoices WHERE external_id='demo2'")["customer_id"]
    svc.sender.send(Message("sms", "972520000002", "בדיקה"))           # לא נרשם ב-messages ⇒ עדיין השבתה
    assert svc.sms_outage() is not None
    svc._log_out(cid, Message("sms", "972520000002", "בדיקה"), "dryrun.ok", clock.now)   # SMS שיצא בפועל
    assert svc.check_sms_outage() == "resolved"
    assert _cards(svc)[0]["needs_owner"] == 0 and svc.dashboard()["sms_outage"] is None
    assert svc.check_sms_outage() is None                             # פעם אחת


def test_recipient_rejection_is_not_an_outage(down):
    svc, clock = down
    svc.sender = _sender(code019=400)
    svc.dispatch()
    clock.now += timedelta(hours=3)
    svc.dispatch()
    assert svc.db.one("SELECT COUNT(*) n FROM audit WHERE action='sms_providers_failed'")["n"] == 0
    assert _cards(svc) == [] and svc.dashboard()["sms_outage"] is None


def test_new_outage_after_recovery_alerts_again(down):
    svc, clock = down
    svc.dispatch()
    clock.now += timedelta(hours=2)
    svc.dispatch()
    cid = svc.db.one("SELECT customer_id FROM invoices WHERE external_id='demo2'")["customer_id"]
    svc._log_out(cid, Message("sms", "972520000002", "x"), "dryrun.ok", clock.now)
    svc.check_sms_outage()
    clock.now += timedelta(minutes=5)
    svc.note_sms_failure(_err())
    clock.now += timedelta(hours=1, minutes=1)
    assert svc.check_sms_outage() == "alerted"
    assert len(_cards(svc)) == 2 and len(_owner_mails(svc)) == 2


def _err():
    e = IntegrationError("x")
    e.sms_provider_outage = True
    return e


# ---------------------------------------------------------------- חוזה מול הבאנר של העיצוב (becedfff)
WEB = Path(__file__).resolve().parents[1] / "web" / "src" / "lib" / "smsOutage.ts"
UI = Path(__file__).resolve().parents[1] / "app" / "ui.html"


def test_banner_contract_matches_server_payload(down):
    """הבאנר ב-/app/ (`SmsOutage` ב-web/src/lib/smsOutage.ts) וב-/ui (`d.sms_outage`) קוראים בדיוק את מה שהשרת
    מחזיר: אותם מפתחות, `over_threshold` אמיתי, ו-`since` ב-ISO עם אזור זמן (Date.parse ⇒ «מאז» בשעון ישראל)."""
    svc, clock = down
    svc.dispatch()
    clock.now += timedelta(hours=2)
    svc.dispatch()
    o = svc.dashboard()["sms_outage"]
    m = re.search(r"interface SmsOutage \{([^}]*)\}", WEB.read_text("utf-8"))
    assert m, "הממשק SmsOutage לא נמצא"
    ts_keys = set(re.findall(r"(\w+)\??:", m.group(1)))
    assert set(o) == ts_keys
    assert o["over_threshold"] is True
    assert datetime.fromisoformat(o["since"]).utcoffset() is not None     # לא שעה «צפה» בלי אזור
    ui = UI.read_text("utf-8")
    assert "d.sms_outage" in ui and 'id="smsWarn"' in ui
