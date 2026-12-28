"""גבי עיצוב 26.12 · שארית מנהל 1035 (ה): «אשלם מחר בתשלום כפול» ⇒ PROMISE + `promise_double_payment` והבהרה רק בסוגריים
בסוף הסיכום. עכשיו התג מגיע לכרטיס (_CARD_TAGS) ⇒ צ׳יפ «❔ «תשלום כפול» — לברר» ב-/app וב-/ui.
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


@pytest.mark.parametrize(("text", "has"), [("אשלם מחר בתשלום כפול", True), ("אשלם ביום חמישי", False),
                                          ("אשלם כפול מחר", False)])
def test_double_payment_tag_on_card(client, text, has):
    assert "promise_double_payment" in _CARD_TAGS
    _inbound(client, text)
    c = [d for d in client.get("/conversation/drafts").json() if d["customer_id"] == 1][-1]
    assert ("promise_double_payment" in c["tags"]) is has, c
