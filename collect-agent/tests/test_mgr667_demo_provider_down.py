"""מנהל 667 (STATUS 666 «הבא» 1): `POST /demo/provider-down?down=0|1` — תקלת ספק מדומה, כדי ש-e2e בדפדפן
(`web/e2e/app-send-error.mjs`) יכסה את כרטיס «תשובה לא נשלחה». הנתיב קיים רק בשירות הדמו (DEMO=1) ורק עם opt-in
`DEMO_FAULT=1`; אף פעם לא על שירות אמיתי/מוזרק. בעל העסק בלבד. down=1 ⇒ שום דבר לא יוצא, והכשל נראה כמו תקלת ספק."""
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import create_app
from tests.conftest import OWNER_TOKEN

H = {"Authorization": f"Bearer {OWNER_TOKEN}"}
ROOT = Path(__file__).resolve().parents[1]


def _client(monkeypatch, fault=True):
    monkeypatch.setenv("DEMO", "1")
    if fault:
        monkeypatch.setenv("DEMO_FAULT", "1")
    else:
        monkeypatch.delenv("DEMO_FAULT", raising=False)
    return TestClient(create_app(owner_token=OWNER_TOKEN))


def _draft(c):
    cust = next(x for x in c.get("/customers", headers=H).json()
                if x["phone"] and not x["opted_out"] and not x["disputed"] and x["phone"].startswith(("05", "07")))
    r = c.post("/conversation/inbound", headers=H,
               json={"channel": "sms", "sender": cust["phone"], "text": "איך אפשר לשלם?"}).json()
    assert r["draft_id"] and not r["auto_sent"]
    return r["draft_id"]


def _cards(c):
    return [m for m in c.get("/owner/inbox", headers=H).json() if m["intent"] == "send_error"]


def test_not_registered_without_opt_in(monkeypatch):
    c = _client(monkeypatch, fault=False)
    assert c.post("/demo/provider-down?down=1", headers=H).status_code == 404


def test_never_on_injected_real_service(svc, monkeypatch):
    monkeypatch.setenv("DEMO", "1")
    monkeypatch.setenv("DEMO_FAULT", "1")
    send = svc.sender.send
    c = TestClient(create_app(svc, owner_token=OWNER_TOKEN))
    assert c.post("/demo/provider-down?down=1", headers=H).status_code == 404
    assert svc.sender.send == send                      # השולח האמיתי לא נעטף


def test_requires_owner_auth_and_valid_value(monkeypatch):
    c = _client(monkeypatch)
    assert c.post("/demo/provider-down?down=1").status_code == 401
    assert c.post("/demo/provider-down?down=1", headers={"Authorization": "Bearer " + "x" * 40}).status_code == 401
    for bad in ("2", "-1"):
        assert c.post(f"/demo/provider-down?down={bad}", headers=H).status_code == 422
    assert c.post("/demo/provider-down", headers=H).status_code == 422


def test_down_fails_send_then_resend_after_recovery(monkeypatch):
    c = _client(monkeypatch)
    svc = c.app.state.svc
    did = _draft(c)
    out0 = len(c.get("/outbox", headers=H).json()["messages"])
    assert c.post("/demo/provider-down?down=1", headers=H).json() == {"down": True}
    assert c.post(f"/conversation/drafts/{did}/approve", headers=H, json={}).json()["status"] == "rejected"
    (card,) = _cards(c)
    assert card["message_id"] == f"senderr-draft:{did}" and "resend_blocked" not in card
    assert len(c.get("/outbox", headers=H).json()["messages"]) == out0      # שום דבר לא יצא
    assert c.post("/demo/provider-down?down=0", headers=H).json() == {"down": False}
    assert c.post(f"/conversation/drafts/{did}/approve", headers=H, json={}).json()["status"] == "sent_dry_run"
    assert _cards(c) == []
    assert len(c.get("/outbox", headers=H).json()["messages"]) == out0 + 1
    assert svc.db.one("SELECT COUNT(*) c FROM audit WHERE action='demo_provider_down'")["c"] == 2


def test_source_guards():
    main = (ROOT / "app" / "main.py").read_text(encoding="utf-8")
    assert 'if demo_service and os.environ.get("DEMO_FAULT") == "1":' in main
    hook = main[main.index('os.environ.get("DEMO_FAULT")'):main.index('@app.get("/reminders"')]
    assert "request.state.is_owner" in hook
    wf = (ROOT.parent / ".github" / "workflows" / "collect-agent.yml").read_text(encoding="utf-8")
    assert "e2e/app-send-error.mjs" in wf
    # ה-opt-in לא מוגדר בשום קובץ הפעלה/פריסה — רק הבדיקה מדליקה אותו
    for f in ("demo.sh", "README.md"):
        assert "DEMO_FAULT" not in (ROOT / f).read_text(encoding="utf-8")
