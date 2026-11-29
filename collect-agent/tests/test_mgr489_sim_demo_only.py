"""מנהל 489 (מבקר 306 🟠 K): «סימולציה: לקוח עונה» לא מנתקת בעלת עסק מחוברת, ומוצגת רק בהדגמה.

- POST /inbound עם סשן משתמש (סיסמה+TOTP) ⇒ 403 מוסבר — לא 401 (שה-SPA מפרש «תוקף הכניסה פג» ומנתק).
- טוקן משותף / חתימת webhook — ללא שינוי; בלי אימות בכלל ⇒ 401 כמקודם.
- /health מצהיר demo_sim: רק כשאין REQUIRE_USER_LOGIN (נתונים אמיתיים בלי כניסה נחסמים בעלייה).
  הממשק מציג את הכרטיס רק אז.
"""
from __future__ import annotations

import re
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import create_app
from tests.test_critic_round201_staff_promise_decision import OWNER_TOKEN, _api

WEB = Path(__file__).resolve().parents[1] / "web" / "src"
MSG = {"channel": "sms", "sender": "050-1234567", "text": "שילמתי כבר"}


def test_user_session_gets_explained_403(svc, clock, monkeypatch):
    api, hdr, _ = _api(svc, clock, monkeypatch)
    for who in ("owner", "staff"):
        r = api.post("/inbound", json=MSG, headers=hdr(who))
        assert r.status_code == 403
        assert "הדגמה" in r.json()["detail"]


def test_session_still_valid_after_sim(svc, clock, monkeypatch):
    api, hdr, _ = _api(svc, clock, monkeypatch)
    h = hdr("owner")
    api.post("/inbound", json=MSG, headers=h)
    assert api.get("/dashboard", headers=h).status_code == 200


def test_no_auth_still_401(svc, clock, monkeypatch):
    api, _hdr, _ = _api(svc, clock, monkeypatch)
    assert api.post("/inbound", json=MSG).status_code == 401
    assert api.post("/inbound", json=MSG, headers={"Authorization": "Bearer garbage"}).status_code == 401


def test_shared_token_demo_unchanged(svc, monkeypatch):
    monkeypatch.delenv("REQUIRE_USER_LOGIN", raising=False)
    svc.sync()
    api = TestClient(create_app(svc, owner_token=OWNER_TOKEN))
    r = api.post("/inbound", json=MSG, headers={"Authorization": f"Bearer {OWNER_TOKEN}"})
    assert r.status_code == 200


def test_health_demo_sim_flag(svc, monkeypatch):
    monkeypatch.delenv("REQUIRE_USER_LOGIN", raising=False)
    assert TestClient(create_app(svc, owner_token=OWNER_TOKEN)).get("/health").json()["demo_sim"] is True
    monkeypatch.setenv("REQUIRE_USER_LOGIN", "1")
    assert TestClient(create_app(svc, owner_token=OWNER_TOKEN)).get("/health").json()["demo_sim"] is False


def test_source_guard_card_and_hint_gated():
    dash = (WEB / "pages" / "Dashboard.tsx").read_text(encoding="utf-8")
    assert "{demoSim && <ReplySim />}" in dash
    assert "health?.demo_sim === true" in dash
    inbox = (WEB / "pages" / "Inbox.tsx").read_text(encoding="utf-8")
    assert re.search(r"demo_sim === true && ' — אפשר לנסות את «סימולציה", inbox)
    assert "demo_sim?: boolean" in (WEB / "api.ts").read_text(encoding="utf-8")
