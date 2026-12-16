"""גבי עיצוב 16.12 (מנהל 839 «נשאר פתוח» א): `overpaid_claim` בכרטיס.

באג: «שילמתי 2400» על חוב 1,200 ₪ — המנוע תייג `overpaid_claim` (839), אבל ה-allowlist של הכרטיס לא כלל אותו ⇒
`/conversation/drafts` החזיר `tags: []`; הכרטיס נראה כמו תשלום מדויק והכפתור «✓ שולם» הציע לסגור את החשבונית
בלי לומר שהסכום שנכתב גבוה מהחוב. עכשיו התג עובר לכרטיס (צ׳יפ ⚠️ ב-/app וב-/ui, נוסח כפתור ב-/app).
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
    assert "overpaid_claim" in _CARD_TAGS


def test_overpaid_card_carries_tag(svc, fake_gi):
    r, d = _draft(svc, fake_gi, "שילמתי 2400")
    assert "overpaid_claim" in r["tags"]
    assert "overpaid_claim" in d["tags"]
    assert d["intent"] == "paid_claim"


def test_exact_payment_has_no_tag(svc, fake_gi):
    """בקרה: תשלום מדויק — בלי התג (הכרטיס הרגיל ביט-זהה)."""
    _, d = _draft(svc, fake_gi, "שילמתי 1200")
    assert "overpaid_claim" not in d["tags"]


def test_api_returns_tag(svc, fake_gi):
    from fastapi.testclient import TestClient

    from app.main import create_app
    from tests.conftest import AUTH, OWNER_TOKEN
    r, _ = _draft(svc, fake_gi, "שילמתי 2400")
    c = TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)
    row = next(x for x in c.get("/conversation/drafts").json() if x["id"] == r["draft_id"])
    assert "overpaid_claim" in row["tags"]


def test_ui_badge_table_has_tag():
    """/ui מקבל את הצ׳יפ מאותה טבלה (sync-ui-notices ⇒ NT.badges) — לא נוסח שני."""
    src = (ROOT / "app" / "ui.html").read_text(encoding="utf-8")
    line = next(x for x in src.splitlines() if x.startswith("const NT="))
    nt = json.loads(line[len("const NT="):].rstrip(";"))
    b = next(b for b in nt["badges"] if b["tag"] == "overpaid_claim")
    assert b["label"].startswith("⚠️") and b["tone"] == "warn"
    assert "בדקו בבנק" in b["title"]
