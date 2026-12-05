"""מנהל 518 (מבקר 329🟠 EE): SMS נכנס זהה מאותו טלפון נבלע כ«כפילות» 90 יום.

ב-019 ה-push הנכנס (`type=incoming_sms&phone&message&dest`) בלי מזהה ובלי זמן ⇒ sha256(raw) זהה גם להודעה חדשה באותו
נוסח. כפילות אמיתית = retry של הספק (דקות) ⇒ חלון SMS_INBOUND_DEDUPE_MIN; אחריו המפתח נתפס מחדש.
DLR / blacklist (ו-InforU, שהוא DLR בלבד) — ללא שינוי: אותו DLR זהה = כפילות לכל חלון השמירה.
"""
from __future__ import annotations

import inspect
from datetime import timedelta

RAW = b"type=incoming_sms&phone=0501234567&message=%D7%A9%D7%99%D7%9C%D7%9E%D7%AA%D7%99&dest=StudioMeir"
DLR = b"shipment_id=abc123&status=102&phone=0501234567"


def _in(svc):
    return svc.db.one("SELECT count(*) n FROM messages WHERE direction='in'")["n"]


def _hooks(svc):
    return svc.db.one("SELECT count(*) n FROM messages WHERE direction='webhook'")["n"]


def test_retry_inside_window_is_duplicate(svc, clock):
    svc.sync()
    svc.sms_webhook_019(RAW)
    clock.now += timedelta(minutes=svc.SMS_INBOUND_DEDUPE_MIN - 1)
    assert svc.sms_webhook_019(RAW).get("duplicate") is True
    assert _in(svc) == 1


def test_same_text_after_window_is_processed(svc, clock):
    svc.sync()
    svc.sms_webhook_019(RAW)
    clock.now += timedelta(minutes=svc.SMS_INBOUND_DEDUPE_MIN + 1)
    r = svc.sms_webhook_019(RAW)
    assert not r.get("duplicate") and r["kind"] == "incoming_sms"
    assert _in(svc) == 2 and _hooks(svc) == 2


def test_reclaimed_key_dedupes_its_own_retry(svc, clock):
    svc.sync()
    svc.sms_webhook_019(RAW)
    clock.now += timedelta(days=10)
    svc.sms_webhook_019(RAW)
    clock.now += timedelta(minutes=1)
    assert svc.sms_webhook_019(RAW).get("duplicate") is True
    assert _in(svc) == 2


def test_three_times_over_days(svc, clock):
    svc.sync()
    for _ in range(3):
        svc.sms_webhook_019(RAW)
        clock.now += timedelta(days=3)
    assert _in(svc) == 3


def test_dlr_duplicate_stays_deduped_long_after(svc, clock):
    svc.sync()
    first = svc.sms_webhook_019(DLR)
    assert first["kind"] == "dlr" and not first.get("duplicate")
    clock.now += timedelta(days=10)
    assert svc.sms_webhook_019(DLR).get("duplicate") is True


def test_inforu_dlr_unchanged(svc, clock):
    raw = b'{"Status":"2","CustomerMessageId":"x1","MessageId":"p1"}'
    svc.sms_webhook_inforu(raw)
    clock.now += timedelta(days=10)
    assert svc.sms_webhook_inforu(raw).get("duplicate") is True


def test_failure_releases_key_then_retry_processed(svc, clock, monkeypatch):
    svc.sync()
    svc.sms_webhook_019(RAW)
    clock.now += timedelta(days=10)
    orig = svc.inbound

    def boom(*a, **k):
        raise RuntimeError("x")
    monkeypatch.setattr(svc, "inbound", boom)
    try:
        svc.sms_webhook_019(RAW)
    except RuntimeError:
        pass
    monkeypatch.setattr(svc, "inbound", orig)
    assert not svc.sms_webhook_019(RAW).get("duplicate")
    assert _in(svc) == 2


def test_source_guard():
    from app import service
    src = inspect.getsource(service)
    assert "window_min=window" in src and "SMS_INBOUND_DEDUPE_MIN" in src
