"""מנהל 923 (שארית 918 (ב) + שארית 920 (א)): `remainder_mismatch` ו-`installments_left_claim` בכרטיס.

באג: «שילמתי 900, חסר עוד 1500» (חוב 1,200 ₪) ו«שילמתי, יש עוד 2 תשלומים» — המנוע תייג את שני האותות (918 / 920),
אבל ה-allowlist של הכרטיס לא כלל אותם ⇒ `/conversation/drafts` החזיר `tags: []`, והאות הופיע רק בתוך שורת הסיכום:
בתור עמוס הכרטיס נראה כמו כל טענת תשלום. עכשיו שני התגים עוברים לכרטיס (צ׳יפ ב-/app וב-/ui מאותה טבלה).
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.conversation import INSTALLMENTS_LEFT_TAG, REMAINDER_MISMATCH_TAG
from app.inbox import _CARD_TAGS
from tests.conftest import gi_doc

ROOT = Path(__file__).resolve().parents[1]
NEW = (REMAINDER_MISMATCH_TAG, INSTALLMENTS_LEFT_TAG)


def _draft(svc, fake_gi, text):
    fake_gi.docs[:] = [gi_doc(1, amount="1200.00", client_id="A")]
    svc.sync()
    r = svc.inbound("sms", "050-1234567", text)
    return r, next(d for d in svc.inbox.drafts() if d["id"] == r["draft_id"])


def test_allowlisted():
    assert NEW == ("remainder_mismatch", "installments_left_claim")
    assert set(NEW) <= set(_CARD_TAGS)


@pytest.mark.parametrize("text", ["שילמתי 900, חסר עוד 1500", "שילמתי 900, נשארו 500",
                                  "I paid 900, 1500 still missing", "שילמתי 1200, חסר עוד 300"])
def test_mismatch_card_carries_tag(svc, fake_gi, text):
    r, d = _draft(svc, fake_gi, text)
    assert REMAINDER_MISMATCH_TAG in r["tags"]
    assert REMAINDER_MISMATCH_TAG in d["tags"] and INSTALLMENTS_LEFT_TAG not in d["tags"]
    assert d["intent"] == "paid_claim"


@pytest.mark.parametrize("text", ["שילמתי, יש עוד 2 תשלומים", "שילמתי, נשאר תשלום אחרון",
                                  "I paid, 2 installments left"])
def test_installments_card_carries_tag(svc, fake_gi, text):
    r, d = _draft(svc, fake_gi, text)
    assert INSTALLMENTS_LEFT_TAG in r["tags"]
    assert INSTALLMENTS_LEFT_TAG in d["tags"] and REMAINDER_MISMATCH_TAG not in d["tags"]
    assert d["intent"] == "paid_claim"


@pytest.mark.parametrize("text", ["שילמתי 1200", "שילמתי 900, נשארו 300", "שילמתי, חסר 300", "שילמתי חלק",
                                  "שילמתי, יש עוד 2 תשלומים?", "שילמתי 2400"])
def test_other_payment_claims_have_neither_tag(svc, fake_gi, text):
    """בקרה: סכומים שמסתכמים, חלקי בלי ספירה, שאלה ותשלום-יתר (אות משלו, 839) ⇒ בלי שני הצ׳יפים החדשים."""
    _, d = _draft(svc, fake_gi, text)
    assert not set(NEW) & set(d["tags"]), d["tags"]


def test_api_returns_tags(svc, fake_gi):
    from fastapi.testclient import TestClient

    from app.main import create_app
    from tests.conftest import AUTH, OWNER_TOKEN
    r, _ = _draft(svc, fake_gi, "שילמתי 900, חסר עוד 1500")
    c = TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)
    row = next(x for x in c.get("/conversation/drafts").json() if x["id"] == r["draft_id"])
    assert REMAINDER_MISMATCH_TAG in row["tags"]


def test_ui_badge_table_has_both():
    """/ui מקבל את הצ׳יפים מאותה טבלה (sync-ui-notices ⇒ NT.badges) — לא נוסח שני."""
    src = (ROOT / "app" / "ui.html").read_text(encoding="utf-8")
    line = next(x for x in src.splitlines() if x.startswith("const NT="))
    by = {b["tag"]: b for b in json.loads(line[len("const NT="):].rstrip(";"))["badges"]}
    m, i = by[REMAINDER_MISMATCH_TAG], by[INSTALLMENTS_LEFT_TAG]
    assert m["tone"] == "warn" and "לא מסתכמים" in m["label"] and "בדקו בבנק" in m["title"]
    assert i["tone"] == "info" and "תשלומים" in i["label"] and "לא סכום" in i["title"]
