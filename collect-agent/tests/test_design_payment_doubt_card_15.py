"""גבי עיצוב 26.12 · ⚖️ משפט 25.12 §15 (שארית מנהל 1006): «העברתי לך את הכסף? לא זוכרת».
המנוע: UNKNOWN + `payment_doubt` + סיכום «שאל/ה אם כבר שילם/ה (לא בטוח/ה)» + טיוטה «תודה על השאלה…».
אבל התג לא הגיע לכרטיס (לא ב-_CARD_TAGS), ולכן כותרת הכרטיס ב-/app וב-/ui אמרה «· לא ברור».
עכשיו התג עובר, והכותרת: «שאל/ה אם כבר שילם/ה (לא בטוח/ה)».
"""
import pytest
from fastapi.testclient import TestClient

from app.inbox import _CARD_TAGS
from app.main import create_app
from tests.conftest import AUTH, OWNER_TOKEN
from tests.test_design_legal_s4_s6_owner import _inbound


@pytest.fixture
def client(svc):
    return TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)


@pytest.mark.parametrize("text", ["העברתי לך את הכסף? לא זוכרת", "did I already pay you? I can't remember",
                                  "שילמתי כבר?"])
def test_doubt_tag_reaches_card(client, text):
    assert "payment_doubt" in _CARD_TAGS
    _inbound(client, text)
    c = [d for d in client.get("/conversation/drafts").json() if d["customer_id"] == 1][-1]
    assert c["intent"] == "unknown" and "payment_doubt" in c["tags"], c
    assert "שאל/ה אם כבר שילם/ה (לא בטוח/ה)" in c["owner_summary"] and "טוען/ת ששילם/ה" not in c["owner_summary"]


def test_plain_unknown_has_no_doubt_tag(client):
    _inbound(client, "בננה סגולה")
    c = [d for d in client.get("/conversation/drafts").json() if d["customer_id"] == 1][-1]
    assert "payment_doubt" not in c["tags"], c
