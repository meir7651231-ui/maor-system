"""גבי עיצוב 23.12 (מבקר 760 בצד הבעלים, אחרי b188b54a): הבטחה על חלק מהחוב — «אשלם 500 ביום שלישי» על 1,200 ₪.

1. כרטיס הטיוטה: התג `partial_promise` לא היה ב-`_CARD_TAGS` ⇒ `/conversation/drafts` החזיר `tags: []` — הכרטיס נראה
   כמו הבטחה על כל החוב (הסכום רק בתוך שורת הסיכום). עכשיו: צ׳יפ 🧩 ב-/app וב-/ui.
2. הבטחה חלקית שפגה (שולם פחות מהסכום שהובטח): הצ׳יפ 💔 אמר «הבטיח/ה לשלם עד 10.11 — עבר בלי תשלום», כאילו הובטח
   הכול ושום דבר לא שולם. עכשיו `/reminders` (list + summary) מחזיר `promise_amount_text` («500 ₪»), והממשק מציג אותו.
   הבטחה על כל החוב ⇒ בלי השדה (ביט-זהה).
"""
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.inbox import _CARD_TAGS
from app.main import create_app
from tests.conftest import AUTH, OWNER_TOKEN
from tests.test_mgr760_backend_promised_agorot import _chips, _next_body, _pay, _promise

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def client(svc):
    return TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)


def test_allowlisted():
    assert "partial_promise" in _CARD_TAGS


def test_card_carries_tag(client):
    _promise(client)
    card = [d for d in client.get("/conversation/drafts").json() if d["customer_id"] == 1][-1]
    assert "partial_promise" in card["tags"] and card["promised_agorot"] == 50000


def test_full_promise_card_no_tag(client):
    _promise(client, "אשלם ביום שלישי")
    card = [d for d in client.get("/conversation/drafts").json() if d["customer_id"] == 1][-1]
    assert "partial_promise" not in card["tags"]


def test_lapsed_partial_carries_amount(client, svc, clock):
    _promise(client)
    _pay(svc, 20000)   # 200 מתוך 500 שהובטחו
    _next_body(client, svc, clock)
    rows = _chips(client)
    assert rows and len(rows) == 2   # summary + list
    assert all(r["promise_amount_text"] == "500 ₪" and r["promise_said"] == "2026-11-10" for r in rows), rows


def test_lapsed_full_promise_has_no_amount(client, svc, clock):
    _promise(client, "אשלם ביום שלישי")
    _next_body(client, svc, clock)
    rows = _chips(client)
    assert rows and all("promise_amount_text" not in r for r in rows), rows


def test_later_full_promise_drops_amount(client, svc, clock):
    """הבטחה חלקית ואחריה «בעצם אשלם הכול» — ההבטחה האחרונה קובעת: בלי סכום חלקי בצ׳יפ."""
    _promise(client)
    client.post("/inbound", json={"sender": "0501234567", "text": "בעצם אשלם הכול ביום רביעי"})
    _next_body(client, svc, clock)
    assert all("promise_amount_text" not in r for r in _chips(client))


def test_ui_badge_and_amount_injected():
    src = (ROOT / "app" / "ui.html").read_text(encoding="utf-8")
    line = next(x for x in src.splitlines() if x.startswith("const NT="))
    nt = json.loads(line[len("const NT="):].rstrip(";"))
    b = next(b for b in nt["badges"] if b["tag"] == "partial_promise")
    assert b["label"].startswith("🧩") and b["tone"] == "info"
    assert ["בלי תשלום", "בלי שהסכום שולם במלואו"] in nt["lapsedAmt"]
