"""גבי עיצוב 27.12 · ⚖️ משפט 25.12 §15 (מומלץ): «אני חושבת ששילמתי, לא בטוחה» נשאר PAID_CLAIM + השהיה, והסיכום כבר
«כתב/ה שאולי שילם/ה (לא בטוח/ה)», אבל כותרת הכרטיס אמרה «טוען/ת ששילם/ה» (טענה מוחלטת). עכשיו תג `paid_hedged`
מגיע לכרטיס ⇒ הכותרת «כתב/ה שאולי שילם/ה (לא בטוח/ה)». «שילמתי» רגיל — ללא שינוי.
"""
import pytest
from fastapi.testclient import TestClient

from app.conversation import Intent, respond
from app.inbox import _CARD_TAGS
from app.main import create_app
from evals.harness import build_ctx
from tests.conftest import AUTH, OWNER_TOKEN
from tests.test_design_legal_s4_s6_owner import _inbound

CTX = build_ctx({"total": 120000, "name": "דנה כהן"})


@pytest.mark.parametrize("text", ["אני חושבת ששילמתי, לא בטוחה", "I think I paid already"])
def test_hedged_tag(text):
    d = respond(text, CTX)
    assert d.intent is Intent.PAID_CLAIM and "paid_hedged" in d.tags, d.tags
    assert "כתב/ה שאולי שילם/ה (לא בטוח/ה)" in d.owner_summary


@pytest.mark.parametrize("text", ["שילמתי", "העברתי לך את הכסף? לא זוכרת", "שילמתי 300"])
def test_no_hedged_tag(text):
    assert "paid_hedged" not in respond(text, CTX).tags


@pytest.fixture
def client(svc):
    return TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)


def test_tag_reaches_card(client):
    assert "paid_hedged" in _CARD_TAGS
    _inbound(client, "אני חושבת ששילמתי, לא בטוחה")
    c = [d for d in client.get("/conversation/drafts").json() if d["customer_id"] == 1][-1]
    assert c["intent"] == "paid_claim" and "paid_hedged" in c["tags"], c
