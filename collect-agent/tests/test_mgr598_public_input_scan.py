"""מנהל 598 — «הבא (6)» של 597: סריקת שאר הנתיבים הציבוריים (webhooks, /u/, /api/pay) לקלט שבור.

הממצא: JSON מקונן עמוק (`[[[[…`, ~10K תווים — מתחת לתקרת 16KB) מעלה `RecursionError` — **לא** `ValueError` —
ולכן עבר את `except ValueError` ב-webhooks של morning/מקור/InforU ⇒ 500 (ובאינפורו: גם שחרור המפתח ונסיון חוזר
אינסופי של הספק). המצופה: 400 «invalid json» ב-morning/מקור, ו-200 «התעלמנו» ב-InforU (עונים 200 תמיד)."""
from __future__ import annotations

import dataclasses

from fastapi.testclient import TestClient

from app.main import create_app
from tests.conftest import OWNER_TOKEN
from tests.test_critic_round350_customer_pages import _links

DEEP = b"[" * 5000 + b"]" * 5000
DEEP_OBJ = b'{"a":' * 2000 + b"1" + b"}" * 2000
BAD_UTF8 = b"\xff\xfe\xfa{"


def _pub(svc, **keys):
    svc.s = dataclasses.replace(svc.s, **keys)
    return TestClient(create_app(svc, owner_token=OWNER_TOKEN), raise_server_exceptions=False)


def test_gi_webhook_deep_json_400(svc, fake_gi):
    pub = _pub(svc, gi_webhook_key="k" * 32)
    for body in (DEEP, DEEP_OBJ, BAD_UTF8):
        r = pub.post("/webhooks/greeninvoice?k=" + "k" * 32, content=body,
                     headers={"content-type": "application/json"})
        assert r.status_code == 400, (body[:8], r.status_code)


def test_source_webhook_deep_json_400(svc):
    from app.demo_data import demo_source_factory
    factory, _ = demo_source_factory()
    svc._source_factory = factory
    pub = _pub(svc, source_webhook_key="swk-test")
    svc.update_settings({"source_system": "icount"})
    for body in (DEEP, DEEP_OBJ, BAD_UTF8):
        r = pub.post("/webhooks/source/icount?k=swk-test", content=body,
                     headers={"content-type": "application/json"})
        assert r.status_code == 400, (body[:8], r.status_code)


def test_inforu_webhook_deep_json_ignored_200(svc, fake_gi):
    pub = _pub(svc, sms_webhook_key="w" * 32)
    for body in (b'{"b":[' + DEEP[:6000] + DEEP[-6000:] + b']}', DEEP_OBJ, BAD_UTF8):
        r = pub.post("/webhooks/sms/inforu?k=" + "w" * 32, content=body)
        assert r.status_code == 200 and r.json().get("ignored") is True, (body[:8], r.status_code)
        # אותו גוף שוב = כפילות (המפתח נתפס, לא שוחרר בחריגה)
        assert pub.post("/webhooks/sms/inforu?k=" + "w" * 32, content=body).json().get("duplicate") is True


def test_019_webhook_bad_bytes_200(svc, fake_gi):
    pub = _pub(svc, sms_webhook_key="w" * 32)
    for body in (BAD_UTF8, DEEP, b"phone=%ff%fe&message=%ff"):
        r = pub.post("/webhooks/sms/019?k=" + "w" * 32, content=body,
                     headers={"content-type": "application/x-www-form-urlencoded"})
        assert r.status_code == 200, (body[:8], r.status_code)


def test_pay_api_deep_json_not_500(svc, fake_gi):
    api, codes, toks = _links(svc)
    for body in (DEEP, DEEP_OBJ, BAD_UTF8):
        r = api.post(f"/api/pay/{codes[0]}/plan", content=body, headers={"content-type": "application/json"})
        assert r.status_code < 500 and "Traceback" not in r.text, (body[:8], r.status_code)
    # /u/ עם גוף זבל — הגוף לא נקרא; עדיין מסיר ומחזיר תשובה תקינה
    r = api.post(f"/u/{toks[0]}", content=BAD_UTF8)
    assert r.status_code == 200


def test_orbit_token_parsers_deep_json_rejected():
    """הטוקן מפוענח **לפני** בדיקת החתימה ⇒ כל אחד יכול לשלוח payload מקונן. «format», לא RecursionError."""
    import base64

    import pytest

    from app import orbit_connect, orbit_entitlement
    payload = base64.urlsafe_b64encode(b"[" * 1500).rstrip(b"=").decode()
    with pytest.raises(orbit_connect.HandoffRejected):
        orbit_connect.parse_claims(payload)
    with pytest.raises(orbit_entitlement.EntitlementRejected):
        orbit_entitlement.parse_claims(payload)
