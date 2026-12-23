"""גבי עיצוב 23.12 (מנהל 860 → עיצוב): `paid_part_repaid` בכרטיס.

באג: «שילמתי 600 בביט ו-600 בצ'ק שחזר אבל העברתי שוב» — המנוע תייג `paid_part_repaid` (860), אבל ה-allowlist של
הכרטיס לא כלל אותו ⇒ `/conversation/drafts` החזיר `tags: []`; הכרטיס נראה כמו תשלום רגיל, והכפתור «✓ שולם» הציע
לסגור בלי לומר שיש שתי תנועות לבדוק (מה שחזר, והתשלום שבא במקומו). עכשיו: צ׳יפ 🔁 ב-/app וב-/ui, וכותרת+חימוש ב-/app.
"""
from __future__ import annotations

import json
from pathlib import Path

from app.inbox import _CARD_TAGS
from tests.conftest import gi_doc

ROOT = Path(__file__).resolve().parents[1]
REPAID = "שילמתי 600 בביט ו-600 בצ'ק שחזר אבל העברתי שוב"


def _draft(svc, fake_gi, text):
    fake_gi.docs[:] = [gi_doc(1, amount="1200.00", client_id="A")]
    svc.sync()
    r = svc.inbound("sms", "050-1234567", text)
    return r, next(d for d in svc.inbox.drafts() if d["id"] == r["draft_id"])


def test_allowlisted():
    assert "paid_part_repaid" in _CARD_TAGS


def test_repaid_card_carries_tag(svc, fake_gi):
    r, d = _draft(svc, fake_gi, REPAID)
    assert "paid_part_repaid" in r["tags"]
    assert "paid_part_repaid" in d["tags"]
    assert d["intent"] == "paid_claim"


def test_plain_paid_claim_has_no_tag(svc, fake_gi):
    """בקרה: «שילמתי 1200» — בלי התג (הכרטיס הרגיל ביט-זהה)."""
    _, d = _draft(svc, fake_gi, "שילמתי 1200")
    assert "paid_part_repaid" not in d["tags"]


def test_api_returns_tag(svc, fake_gi):
    from fastapi.testclient import TestClient

    from app.main import create_app
    from tests.conftest import AUTH, OWNER_TOKEN
    r, _ = _draft(svc, fake_gi, REPAID)
    c = TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)
    row = next(x for x in c.get("/conversation/drafts").json() if x["id"] == r["draft_id"])
    assert "paid_part_repaid" in row["tags"]


def test_ui_badge_table_has_tag():
    src = (ROOT / "app" / "ui.html").read_text(encoding="utf-8")
    line = next(x for x in src.splitlines() if x.startswith("const NT="))
    nt = json.loads(line[len("const NT="):].rstrip(";"))
    b = next(b for b in nt["badges"] if b["tag"] == "paid_part_repaid")
    assert b["label"].startswith("🔁") and b["tone"] == "warn"
    assert "התשלום החוזר באמת נכנס" in b["title"]
