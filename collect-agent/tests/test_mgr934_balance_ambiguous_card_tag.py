"""מנהל 934 (שארית 926 (א)): `balance_ambiguous` בכרטיס.

באג: «שילמתי היום היתרה 300» (חוב 1,200 ₪) — מאז 926 המנוע לא מנחש אם 300 היא היתרה ששולמה או היתרה שנשארה ומתייג
`balance_ambiguous`, אבל ה-allowlist של הכרטיס לא כלל את התג ⇒ `/conversation/drafts` החזיר `tags: []` וההסבר הופיע
רק בתוך שורת הסיכום: בתור עמוס הכרטיס נראה כמו כל תשלום חלקי. עכשיו התג עובר לכרטיס (צ׳יפ ❔ ב-/app וב-/ui מאותה טבלה).
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.conversation import BALANCE_AMBIGUOUS_TAG, REMAINDER_MISMATCH_TAG
from app.inbox import _CARD_TAGS
from tests.conftest import gi_doc

ROOT = Path(__file__).resolve().parents[1]


def _draft(svc, fake_gi, text):
    fake_gi.docs[:] = [gi_doc(1, amount="1200.00", client_id="A")]
    svc.sync()
    r = svc.inbound("sms", "050-1234567", text)
    return r, next(d for d in svc.inbox.drafts() if d["id"] == r["draft_id"])


def test_allowlisted():
    assert BALANCE_AMBIGUOUS_TAG == "balance_ambiguous" and BALANCE_AMBIGUOUS_TAG in _CARD_TAGS


@pytest.mark.parametrize("text", ["שילמתי היום היתרה 300", "העברתי היום היתרה 300", "שילמתי אתמול היתרה של 300 שקל"])
def test_ambiguous_card_carries_tag(svc, fake_gi, text):
    r, d = _draft(svc, fake_gi, text)
    assert BALANCE_AMBIGUOUS_TAG in r["tags"]
    assert BALANCE_AMBIGUOUS_TAG in d["tags"] and REMAINDER_MISMATCH_TAG not in d["tags"]
    assert d["intent"] == "paid_claim"


@pytest.mark.parametrize("text", ["שילמתי היום, היתרה 300", "שילמתי היום היתרה היא 300", "שילמתי היתרה 300",
                                  "שילמתי היום את היתרה 300", "שילמתי 1200", "שילמתי חלק", "שילמתי היום היתרה 300?"])
def test_unambiguous_claims_have_no_chip(svc, fake_gi, text):
    """בקרה: יתרה עם מפריד / אוגד, «את היתרה», תשלום מלא, חלקי רגיל ושאלה ⇒ בלי הצ׳יפ."""
    _, d = _draft(svc, fake_gi, text)
    assert BALANCE_AMBIGUOUS_TAG not in d["tags"], d["tags"]


def test_api_returns_tag(svc, fake_gi):
    from fastapi.testclient import TestClient

    from app.main import create_app
    from tests.conftest import AUTH, OWNER_TOKEN
    r, _ = _draft(svc, fake_gi, "שילמתי היום היתרה 300")
    c = TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)
    row = next(x for x in c.get("/conversation/drafts").json() if x["id"] == r["draft_id"])
    assert BALANCE_AMBIGUOUS_TAG in row["tags"]


def test_ui_badge_table_has_it():
    """/ui מקבל את הצ׳יפ מאותה טבלה (sync-ui-notices ⇒ NT.badges) — לא נוסח שני."""
    src = (ROOT / "app" / "ui.html").read_text(encoding="utf-8")
    line = next(x for x in src.splitlines() if x.startswith("const NT="))
    by = {b["tag"]: b for b in json.loads(line[len("const NT="):].rstrip(";"))["badges"]}
    a = by[BALANCE_AMBIGUOUS_TAG]
    assert a["tone"] == "warn" and "לא ברור" in a["label"] and "בדקו בבנק" in a["title"]
    assert "לא אושר ללקוח" in a["title"]
