"""גבי עיצוב 26.12 · ⚖️ משפט 26.12 §19 (שארית 812 (א)): «התייעצתי עם עו״ד, מה הסכום?» ⇒ רצפת-מגן (auto_send=False,
מענה אוטומטי אסור), אבל הכרטיס אמר «שאל/ה איך משלמים — **נשלח** קישור תשלום» — שום דבר לא נשלח לפני אישור. עכשיו:
«— הוכנה טיוטה עם קישור — ממתינה לאישורך». רק בכרטיס רצפת-מגן; HOW_TO_PAY רגיל — בלי שינוי (נעול במקום אחר).
"""
import pytest
from fastapi.testclient import TestClient

from app.conversation import floor_draft_wording_19, respond
from app.main import create_app
from evals.harness import build_ctx
from tests.conftest import AUTH, OWNER_TOKEN
from tests.test_design_legal_s4_s6_owner import _inbound

CTX = build_ctx({"total": 120000, "name": "דנה כהן"})
DRAFT = "— הוכנה טיוטה עם קישור — ממתינה לאישורך."


@pytest.fixture
def client(svc):
    return TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)


@pytest.mark.parametrize("text", ["התייעצתי עם עו״ד, מה הסכום?", "דיברתי עם עורך דין, איך משלמים?"])
def test_floor_card_says_draft_not_sent(text):
    d = respond(text, CTX)
    assert "protective_floor" in d.tags and d.auto_send is False, d
    assert DRAFT in d.owner_summary and "נשלח קישור" not in d.owner_summary, d.owner_summary
    assert d.reply and "pay.example" not in d.owner_summary   # הטיוטה עצמה לא השתנתה


def test_regular_how_to_pay_unchanged():
    d = respond("מה הסכום?", CTX)
    assert "protective_floor" not in d.tags and "— נשלח קישור תשלום." in d.owner_summary


def test_split_link_variant_and_none():
    assert floor_draft_wording_19("X שאל/ה איך משלמים — נשלח קישור ל-#1; על #2 אין קישור.") == \
        "X שאל/ה איך משלמים — הוכנה טיוטה עם קישור (ממתינה לאישורך) ל-#1; על #2 אין קישור."
    assert floor_draft_wording_19(None) is None and floor_draft_wording_19("אחר") == "אחר"


def test_card_via_api(client):
    _inbound(client, "התייעצתי עם עו״ד, מה הסכום?")
    c = [d for d in client.get("/conversation/drafts").json() if d["customer_id"] == 1][-1]
    assert DRAFT in c["owner_summary"] and "lawyer_mentioned" in c["tags"], c
