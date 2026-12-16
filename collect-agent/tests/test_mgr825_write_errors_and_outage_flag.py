"""מנהל 825 (המשך 599) — הכרעת גבי חיבורים 16.12.

(1) WriteError / WriteTimeout / LocalProtocolError נשארים «ייתכן שיצאה»: כתיבת הנתח האחרון יכולה להיכשל אחרי שכל הבקשה
    כבר אצל השרת; LocalProtocolError של h11 נזרק גם באמצע הגוף. סיווג «ודאי לא יצאה» היה מפעיל גיבוי ⇒ SMS כפול.
    ההוכחה כאן מקצה לקצה דרך DryRunSender: הכשל ב-019 לא מגיע ל-InforU (קריאה אחת בלבד) ו-err.maybe_sent=True.
(2) `sms_provider_outage` ב-app/channels.py לא מחפש יותר "Timeout" בטקסט השגיאה (כל כשל תעבורה כבר retryable);
    דחייה לא-retryable של הספק שבמקרה מכילה את המילה Timeout (019 status=5 «Timeout parameter invalid») אינה השבתה.
"""
from __future__ import annotations

from pathlib import Path

import httpx
import pytest

from app.channels import DryRunSender, Message
from app.integrations.base import IntegrationError, transport_maybe_sent
from app.integrations.email import SmtpEmail
from app.integrations.sms import InforUSms, Sms019

OK_019 = "<sms><status>0</status><message>ok</message><shipment_id>s-9</shipment_id></sms>"


def _sender(h019, hinf):
    return DryRunSender(
        sms=[Sms019("u", "t", "Gabi", transport=httpx.MockTransport(h019)),
             InforUSms("u", "t", "Gabi", transport=httpx.MockTransport(hinf))],
        email=SmtpEmail("smtp.gabi.example", 587, "", "", "owner@example.com"),
        allow_mock_transport=True)


WRITE_SIDE = [httpx.WriteError, httpx.WriteTimeout, httpx.LocalProtocolError]


@pytest.mark.parametrize("exc", WRITE_SIDE)
def test_write_side_errors_stay_maybe_sent(exc):
    assert transport_maybe_sent(exc("x")) is True


@pytest.mark.parametrize("exc", WRITE_SIDE)
def test_write_side_error_does_not_fail_over_to_backup(exc):
    calls = {"inf": 0}

    def h019(r):
        raise exc("boom", request=r) if exc is not httpx.LocalProtocolError else exc("boom")

    def hinf(_r):
        calls["inf"] += 1
        return httpx.Response(200, json={"StatusId": 1})
    with pytest.raises(IntegrationError) as e:
        _sender(h019, hinf).send(Message("sms", "972500000001", "x"))
    assert e.value.maybe_sent is True
    assert calls["inf"] == 0, "ייתכן ש-019 שלח — אסור לשלוח שוב דרך ערוץ הגיבוי"


def test_provider_rejection_mentioning_timeout_is_not_outage():
    def rej(_r):                                 # 019 status=5 = דחיית בקשה (לא retryable), הטקסט מכיל «Timeout»
        return httpx.Response(200, text="<sms><status>5</status><message>Timeout parameter invalid</message></sms>")
    with pytest.raises(IntegrationError) as e:
        _sender(rej, rej).send(Message("sms", "972500000001", "x"))
    assert "Timeout" in e.value.internal_detail
    assert e.value.sms_provider_outage is False
    assert e.value.maybe_sent is False


@pytest.mark.parametrize("exc", [httpx.ReadTimeout, httpx.ConnectTimeout, httpx.ConnectError])
def test_transport_failure_on_both_is_still_outage(exc):
    def boom(r):
        raise exc("down", request=r)
    with pytest.raises(IntegrationError) as e:
        _sender(boom, boom).send(Message("sms", "972500000001", "x"))
    assert e.value.sms_provider_outage is True


def test_source_no_timeout_string_in_outage_flag():
    src = (Path(__file__).resolve().parents[1] / "app" / "channels.py").read_text(encoding="utf-8")
    block = src.split("err.sms_provider_outage =", 1)[1].split("err.sms_account_blocked", 1)[0]
    assert '"Timeout"' not in block.split("#", 1)[0]
