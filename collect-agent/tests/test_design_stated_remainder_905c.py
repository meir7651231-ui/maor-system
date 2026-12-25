"""גבי עיצוב 25.12 · שארית 905 (ג): «שילמתי, לא הכל — חסר 300» — היתרה שהלקוח/ה נקב/ה הגיעה לבעל העסק רק בסוגריים
בסיכום, בלי תג ובלי שדה בכרטיס. עכשיו: התג `stated_remainder` + `stated_remainder_text` (מעוצב במטבע החוב, כמו
הסיכום) בכרטיס ⇒ צ׳יפ «🧾 לדבריו/ה נשארו 300 ₪». רק כשהמנוע באמת קרא יתרה מוצהרת וסבירה (911/912/914/915 בחוץ).
"""
from dataclasses import replace

import pytest
from fastapi.testclient import TestClient

from app.conversation import STATED_REMAINDER_TAG, respond
from app.inbox import _CARD_TAGS
from app.main import create_app
from evals.harness import build_ctx
from tests.conftest import AUTH, OWNER_TOKEN
from tests.test_design_legal_s4_s6_owner import _inbound

CTX = build_ctx({"total": 120000, "name": "דנה כהן"})


@pytest.fixture
def client(svc):
    return TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)


@pytest.mark.parametrize("text", ["שילמתי, לא הכל — חסר 300", "שילמתי חלק, נשאר 300", "I paid part, 300 is still left"])
def test_stated_remainder_tag_and_text(text):
    d = respond(text, CTX)
    assert STATED_REMAINDER_TAG in d.tags and d.stated_remainder_agorot == 30000, d
    assert d.stated_remainder_text == "300 ₪", d
    assert "נשארו 300 ₪" in d.owner_summary   # הסיכום לא השתנה


@pytest.mark.parametrize("text", ["שילמתי 900", "שילמתי, לא חסר 300", "שילמתי, חסר עוד 1500", "חסר לי 300 לשכר דירה",
                                  "שילמתי, חסר 300?", "שילמתי, חסר עוד 300 דולר"])
def test_no_chip_when_not_a_stated_reasonable_remainder(text):
    d = respond(text, CTX)
    assert STATED_REMAINDER_TAG not in d.tags and d.stated_remainder_text is None, (text, d.tags)


def test_currency_follows_debt():
    usd = replace(CTX, invoices=[replace(i, currency="USD") for i in CTX.invoices])
    assert usd.currency == "USD" and not usd.mixed_currency
    d = respond("I paid part, 300 is still left", usd)
    assert STATED_REMAINDER_TAG in d.tags, d.tags
    txt = d.stated_remainder_text
    assert txt and "₪" not in txt and txt in d.owner_summary, d


def test_card_carries_tag_and_text(client):
    assert STATED_REMAINDER_TAG in _CARD_TAGS
    _inbound(client, "שילמתי, לא הכל — חסר 300")
    c = [d for d in client.get("/conversation/drafts").json() if d["customer_id"] == 1][-1]
    assert STATED_REMAINDER_TAG in c["tags"] and c["stated_remainder_text"], c
    assert c["stated_remainder_text"] in c["owner_summary"]


def test_plain_partial_card_has_no_text(client):
    _inbound(client, "שילמתי 900")
    c = [d for d in client.get("/conversation/drafts").json() if d["customer_id"] == 1][-1]
    assert STATED_REMAINDER_TAG not in c["tags"] and c.get("stated_remainder_text") is None, c
