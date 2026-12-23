"""גבי עיצוב 23.12 (מנהל 948 / מבקר 769): `offline_method_question` בכרטיס.

באג: «אפשר לשלם במזומן?» — המנוע תייג `offline_method_question` (948), אבל ה-allowlist של הכרטיס לא כלל אותו ⇒
`/conversation/drafts` החזיר `tags: []`. הכרטיס נראה כמו «שאל/ה איך משלמים» רגיל, עם טיוטת קישור מוכנה לאישור,
והשאלה עצמה (מזומן / צ׳ק — רק בעל העסק יודע) הופיעה רק בתוך שורת הסיכום. עכשיו: צ׳יפ 💵 ב-/app וב-/ui.
"""
from __future__ import annotations

import json
from pathlib import Path

from app.inbox import _CARD_TAGS
from tests.conftest import gi_doc

ROOT = Path(__file__).resolve().parents[1]


def _draft(svc, fake_gi, text):
    fake_gi.docs[:] = [gi_doc(1, amount="1200.00", client_id="A")]
    svc.sync()
    r = svc.inbound("sms", "050-1234567", text)
    return r, next(d for d in svc.inbox.drafts() if d["id"] == r["draft_id"])


def test_allowlisted():
    assert "offline_method_question" in _CARD_TAGS


def test_cash_question_card_carries_tag(svc, fake_gi):
    r, d = _draft(svc, fake_gi, "אפשר לשלם במזומן?")
    assert "offline_method_question" in r["tags"]
    assert "offline_method_question" in d["tags"]
    assert d["intent"] == "how_to_pay"


def test_plain_how_to_pay_has_no_tag(svc, fake_gi):
    """בקרה: «איך משלמים?» — בלי התג (הכרטיס הרגיל ביט-זהה)."""
    _, d = _draft(svc, fake_gi, "איך משלמים?")
    assert "offline_method_question" not in d["tags"]


def test_api_returns_tag(svc, fake_gi):
    from fastapi.testclient import TestClient

    from app.main import create_app
    from tests.conftest import AUTH, OWNER_TOKEN
    r, _ = _draft(svc, fake_gi, "can I pay by check?")
    c = TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)
    row = next(x for x in c.get("/conversation/drafts").json() if x["id"] == r["draft_id"])
    assert "offline_method_question" in row["tags"]


def test_ui_badge_table_has_tag():
    """/ui מקבל את הצ׳יפ מאותה טבלה (sync-ui-notices ⇒ NT.badges) — לא נוסח שני."""
    src = (ROOT / "app" / "ui.html").read_text(encoding="utf-8")
    line = next(x for x in src.splitlines() if x.startswith("const NT="))
    nt = json.loads(line[len("const NT="):].rstrip(";"))
    b = next(b for b in nt["badges"] if b["tag"] == "offline_method_question")
    assert b["label"].startswith("💵") and b["tone"] == "warn"
    assert "לא עונה על השאלה" in b["title"]
