"""מנהל 872 (שארית 871 ב): `customer_side_issue` בכרטיס.

באג: «הטלפון שלי לא עובד» — המנוע תייג `customer_side_issue` (871: תקלה אצל הלקוח, לא מחלוקת), אבל ה-allowlist של
הכרטיס לא כלל את התג ⇒ `/conversation/drafts` החזיר `tags: []`, והכרטיס הוצג כ«לא זיהיתי» רגיל: ההסבר «לא על החוב,
התזכורות ממשיכות» הופיע רק בתוך שורת הסיכום. עכשיו התג עובר לכרטיס (צ׳יפ 🔧 ב-/app וב-/ui מאותה טבלה).
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.conversation import CUSTOMER_SIDE_TAG
from app.inbox import _CARD_TAGS
from tests.conftest import gi_doc

ROOT = Path(__file__).resolve().parents[1]


def _draft(svc, fake_gi, text):
    fake_gi.docs[:] = [gi_doc(1, amount="1200.00", client_id="A")]
    svc.sync()
    r = svc.inbound("sms", "050-1234567", text)
    return r, next(d for d in svc.inbox.drafts() if d["id"] == r["draft_id"])


def test_allowlisted():
    assert CUSTOMER_SIDE_TAG == "customer_side_issue"
    assert CUSTOMER_SIDE_TAG in _CARD_TAGS


@pytest.mark.parametrize("text", ["הטלפון שלי לא עובד", "האינטרנט אצלנו לא עובד", "המחשב שלי התקלקל"])
def test_customer_side_card_carries_tag(svc, fake_gi, text):
    r, d = _draft(svc, fake_gi, text)
    assert CUSTOMER_SIDE_TAG in r["tags"]
    assert d["tags"] == [CUSTOMER_SIDE_TAG]
    assert d["intent"] == "unknown"
    assert "🔧" in d["owner_summary"]


@pytest.mark.parametrize("text", ["הטלפון לא עובד", "הטלפון שלי לא עובד מאז שתיקנתם אותו", "המוצר לא עובד"])
def test_dispute_has_no_tag(svc, fake_gi, text):
    """בקרה: בלי שייכות / פנייה לעסק / המוצר ⇒ נשאר מחלוקת, בלי צ׳יפ 🔧."""
    r, d = _draft(svc, fake_gi, text)
    assert r["intent"] == "dispute"
    assert CUSTOMER_SIDE_TAG not in d["tags"]


def test_promise_with_broken_phone_has_no_tag(svc, fake_gi):
    """בקרה: «הטלפון שלי לא עובד, אשלם מחר» ⇒ הבטחה (871) — לא כרטיס 🔧."""
    fake_gi.docs[:] = [gi_doc(1, amount="1200.00", client_id="A")]
    svc.sync()
    r = svc.inbound("sms", "050-1234567", "הטלפון שלי לא עובד, אשלם מחר")
    assert r["intent"] == "promise"
    assert CUSTOMER_SIDE_TAG not in r["tags"]


def test_api_returns_tag(svc, fake_gi):
    from fastapi.testclient import TestClient

    from app.main import create_app
    from tests.conftest import AUTH, OWNER_TOKEN
    r, _ = _draft(svc, fake_gi, "הטלפון שלי לא עובד")
    c = TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)
    row = next(x for x in c.get("/conversation/drafts").json() if x["id"] == r["draft_id"])
    assert row["tags"] == [CUSTOMER_SIDE_TAG]


def test_ui_badge_table_has_tag():
    """/ui מקבל את הצ׳יפ מאותה טבלה (sync-ui-notices ⇒ NT.badges) — לא נוסח שני."""
    src = (ROOT / "app" / "ui.html").read_text(encoding="utf-8")
    line = next(x for x in src.splitlines() if x.startswith("const NT="))
    nt = json.loads(line[len("const NT="):].rstrip(";"))
    b = next(b for b in nt["badges"] if b["tag"] == CUSTOMER_SIDE_TAG)
    assert b["label"].startswith("🔧") and b["tone"] == "info"
    assert "לא מחלוקת על החוב" in b["title"] and "התזכורות ממשיכות" in b["title"]
