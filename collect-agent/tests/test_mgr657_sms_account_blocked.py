"""מנהל 657 · מבקר 424 HHHHHHH (בעלות: אינטגרציות): תקלה ברמת **החשבון** אצל ספק ה-SMS — 401/403,
«not enough credit», «bad sender» (סיסמה שפגה, יתרה שנגמרה, שם שולח שבוטל) — לא זוהתה כהשבתה: לא retryable ⇒
לא `sms_provider_outage` ⇒ 30 שעות של `send_failed` בלי כרטיס ובלי מייל, והגיבוי InforU אפילו לא נוסה.

עכשיו: `ProviderError.account` (classify_status 401/402/403 + מילות מפתח בהודעת הספק) ⇒ (1) Notifier עובר ל-InforU,
(2) כשגם הוא נכשל ⇒ השבתה עם `account=True` ⇒ כרטיס «חשבון ה-SMS חסום» + מייל **מהכשל הראשון** (בלי סף השעה).
דחייה של נמען (400 / מספר לא תקין) — עדיין לא נספרת.
"""
from __future__ import annotations

from datetime import timedelta

import httpx
import pytest

from app.channels import DryRunSender, Message
from app.demo import build_demo_service
from app.integrations.base import IntegrationError, classify_status
from app.integrations.email import SmtpEmail
from app.integrations.sms import InforUSms, Sms019, sms_account_error

OK_019 = "<sms><status>0</status><message>ok</message><shipment_id>s-9</shipment_id></sms>"
OK_INFORU = '{"StatusId": 1, "Data": {"MessageId": "inf-1"}}'
NO_CREDIT = "<sms><status>3</status><message>not enough credit</message></sms>"
BAD_SENDER = "<sms><status>5</status><message>bad sender</message></sms>"
BAD_PHONE = "<sms><status>4</status><message>invalid destination phone</message></sms>"


def _sender(r019, rinf):
    return DryRunSender(
        sms=[Sms019("u", "t", "Gabi", transport=httpx.MockTransport(r019)),
             InforUSms("u", "t", "Gabi", transport=httpx.MockTransport(rinf))],
        email=SmtpEmail("smtp.gabi.example", 587, "", "", "owner@example.com"),
        allow_mock_transport=True)


def _msg():
    return Message("sms", "0501234567", "תזכורת")


@pytest.mark.parametrize("r019", [
    lambda r: httpx.Response(401, text="unauthorized"),
    lambda r: httpx.Response(403),
    lambda r: httpx.Response(200, text=NO_CREDIT),
    lambda r: httpx.Response(200, text=BAD_SENDER),
])
def test_account_error_at_019_fails_over_to_inforu(r019):
    s = _sender(r019, lambda r: httpx.Response(200, text=OK_INFORU))
    s.send(_msg())
    rec = s.sent[-1]
    assert rec["provider"] == "inforu", rec["delivery"]
    assert rec["delivery"]["attempts"][0]["provider"] == "019"


def test_both_accounts_blocked_is_outage_with_account_flag():
    s = _sender(lambda r: httpx.Response(200, text=NO_CREDIT), lambda r: httpx.Response(401))
    with pytest.raises(IntegrationError) as ei:
        s.send(_msg())
    assert ei.value.sms_provider_outage and ei.value.sms_account_blocked


def test_recipient_rejection_is_not_outage_and_no_failover():
    calls = []

    def inf(r):
        calls.append(r)
        return httpx.Response(200, text=OK_INFORU)
    s = _sender(lambda r: httpx.Response(200, text=BAD_PHONE), inf)
    with pytest.raises(IntegrationError) as ei:
        s.send(_msg())
    assert not ei.value.sms_provider_outage and not ei.value.sms_account_blocked
    assert calls == []                                   # דחיית נמען ⇒ לא מציקים בספק נוסף
    s400 = _sender(lambda r: httpx.Response(400), inf)
    with pytest.raises(IntegrationError) as ei:
        s400.send(_msg())
    assert not ei.value.sms_provider_outage


def test_classify_and_keywords():
    req = httpx.Request("POST", "https://x")
    assert classify_status("019", httpx.Response(401, request=req)).account
    assert classify_status("019", httpx.Response(403, request=req)).account
    assert not classify_status("019", httpx.Response(400, request=req)).account
    assert not classify_status("019", httpx.Response(503, request=req)).account
    for m in ("not enough credit", "Insufficient balance", "bad sender", "Sender not approved",
              "invalid token", "account suspended", "אין יתרה", "שם השולח לא מאושר"):
        assert sms_account_error(m), m
    for m in ("invalid destination phone", "message too long", "", "ok"):
        assert not sms_account_error(m), m


def _cards(svc):
    return svc.db.q("SELECT * FROM messages WHERE intent='sms_outage' AND needs_owner=1")


def test_service_alerts_on_first_account_failure_with_specific_text():
    svc, _, clock = build_demo_service()
    svc.sync()
    svc.sender = _sender(lambda r: httpx.Response(200, text=NO_CREDIT), lambda r: httpx.Response(401))
    for rid in svc.plan():
        try:
            svc.approve(rid)
        except ValueError:
            pass
    svc.dispatch()                                      # כשל ראשון — בלי לחכות שעה
    svc.dispatch()
    cards = _cards(svc)
    assert len(cards) == 1, cards
    assert "דחה את החשבון" in cards[0]["body"] and "יתרה" in cards[0]["body"]
    o = svc.sms_outage()
    assert o and o["account"] and o["over_threshold"]
    mails = [m for m in svc.sender.sent if m.get("audience") == "owner" and m["channel"] == "email"]
    assert any("חשבון ה-SMS חסום" in (m.get("subject") or "") for m in mails), mails
    # החשבון חזר לפעול ⇒ SMS יוצא ⇒ הכרטיס יורד
    svc.sender = _sender(lambda r: httpx.Response(200, text=OK_019), lambda r: httpx.Response(200, text=OK_INFORU))
    svc.sender.email = None

    clock.now += timedelta(hours=1)
    svc.dispatch()
    svc.dispatch()                                      # check_sms_outage רץ בתחילת הסבב
    assert svc.db.one("SELECT 1 FROM messages WHERE direction='out' AND channel='sms'")
    assert _cards(svc) == []


def test_transient_outage_still_waits_an_hour_control():
    svc, _, _ = build_demo_service()
    svc.sync()
    svc.sender = _sender(lambda r: httpx.Response(503), lambda r: httpx.Response(503))
    svc.sender.email = None
    for rid in svc.plan():
        try:
            svc.approve(rid)
        except ValueError:
            pass
    svc.dispatch()
    o = svc.sms_outage()
    assert o and not o["account"] and not o["over_threshold"]
    assert _cards(svc) == []
