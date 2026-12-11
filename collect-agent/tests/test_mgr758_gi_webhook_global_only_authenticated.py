"""מנהל 758 · מבקר 501 IIIIIIIIII: הדלי הגלובלי `gi_webhook_global` נצרך רק ע״י webhook עם מפתח נכון.

היה: `main.rate_limit` צרך את הדלי (6 לדקה, לכל העולם) לפני בדיקת המפתח ⇒ 6 קריאות עם `?k=` שגוי (403)
חסמו ב-429 את ה-webhook האמיתי של morning, והלקוח ששילם המשיך לקבל תזכורות עד הסבב הבא.
"""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.ratelimit import RateLimiter, Rule
from tests.conftest import OWNER_TOKEN


@pytest.fixture
def api(svc, monkeypatch):
    svc.s = replace(svc.s, gi_webhook_key="gwk-real", source_webhook_key="swk-real", source_system="icount")
    calls = []
    monkeypatch.setattr(svc, "sync", lambda *a, **k: calls.append(1) or {"open": 0, "closed": 0})
    rl = RateLimiter(rules={"gi_webhook_global": Rule(2, 60), "webhook": Rule(5, 60),
                            "webhook_auth": Rule(3000, 60)})
    c = TestClient(create_app(svc, owner_token=OWNER_TOKEN, limiter=rl))
    c.sync_calls = calls
    return c


def test_wrong_key_does_not_consume_global_bucket(api):
    for _ in range(4):
        assert api.post("/webhooks/greeninvoice?k=guess", json={"id": "x"}).status_code == 403
    assert api.post("/webhooks/greeninvoice?k=gwk-real", json={"id": "d1"}).status_code == 200
    assert api.post("/webhooks/greeninvoice?k=gwk-real", json={"id": "d2"}).status_code == 200
    assert api.sync_calls, "ה-webhook האמיתי לא הגיע לסנכרון"


def test_missing_key_does_not_consume_global_bucket(api):
    for _ in range(4):
        assert api.post("/webhooks/greeninvoice", json={"id": "x"}).status_code == 403
    assert api.post("/webhooks/greeninvoice?k=gwk-real", json={"id": "d1"}).status_code == 200


def test_source_webhook_wrong_key_does_not_consume_global_bucket(api):
    for _ in range(4):
        assert api.post("/webhooks/source/icount?k=guess", json={"id": "x"}).status_code == 403
    assert api.post("/webhooks/greeninvoice?k=gwk-real", json={"id": "d1"}).status_code == 200


def test_authenticated_calls_still_limited_globally(api):
    codes = [api.post("/webhooks/greeninvoice?k=gwk-real", json={"id": f"d{i}"}).status_code for i in range(3)]
    assert codes == [200, 200, 429]


def test_global_bucket_shared_between_gi_and_source_when_authenticated(api):
    assert api.post("/webhooks/greeninvoice?k=gwk-real", json={"id": "d1"}).status_code == 200
    assert api.post("/webhooks/source/icount?k=swk-real", json={"id": "d2"}).status_code in (200, 404)
    assert api.post("/webhooks/greeninvoice?k=gwk-real", json={"id": "d3"}).status_code == 429


def test_guesses_still_hit_per_ip_bucket(api):
    codes = [api.post("/webhooks/greeninvoice?k=guess", json={"id": "x"}).status_code for _ in range(6)]
    assert codes == [403] * 5 + [429]
    # הספק המאומת לא חולק את הדלי הזה, ולא נפגע
    assert api.post("/webhooks/greeninvoice?k=gwk-real", json={"id": "d1"}).status_code == 200


def test_key_of_other_webhook_is_not_accepted_for_global_bucket(api):
    """מפתח המקור האחר על נתיב חשבונית ירוקה = מפתח שגוי: 403 ובלי צריכה."""
    for _ in range(4):
        assert api.post("/webhooks/greeninvoice?k=swk-real", json={"id": "x"}).status_code == 403
    assert api.post("/webhooks/greeninvoice?k=gwk-real", json={"id": "d1"}).status_code == 200


def test_unconfigured_key_never_consumes(svc, monkeypatch):
    svc.s = replace(svc.s, gi_webhook_key="")
    rl = RateLimiter(rules={"gi_webhook_global": Rule(1, 60)})
    c = TestClient(create_app(svc, owner_token=OWNER_TOKEN, limiter=rl))
    for _ in range(3):
        assert c.post("/webhooks/greeninvoice?k=", json={"id": "x"}).status_code == 403
    assert rl.check("gi_webhook_global", "*") is None, "הדלי נצרך בלי מפתח מוגדר"


def test_source_guard_global_bucket_behind_key_check():
    src = Path(__file__).resolve().parents[1].joinpath("app", "main.py").read_text(encoding="utf-8")
    i = src.index('rl.check("gi_webhook_global", "*")')
    assert "_webhook_key_ok(request)" in src[i - 250:i], "הדלי הגלובלי חייב להיצרך רק אחרי בדיקת המפתח"
