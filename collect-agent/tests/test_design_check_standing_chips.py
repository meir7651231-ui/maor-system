"""גבי עיצוב 27.12 · שאריות 866 (א) / 867 (א) / 864: `postdated_check`, `check_voided`, `standing_order_cancelled`
— המנוע מסמן, אבל התגים לא עברו לכרטיס (לא ב-_CARD_TAGS) ⇒ אין צ׳יפ.
עכשיו: 📅 צ׳ק דחוי · 🚫 צ׳ק שבוטל / חזר · 🔁 הוראת קבע בוטלה.
"""
import pytest
from fastapi.testclient import TestClient

from app.inbox import _CARD_TAGS
from app.main import create_app
from tests.conftest import AUTH, OWNER_TOKEN
from tests.test_design_legal_s4_s6_owner import _inbound

TAGS = ("postdated_check", "check_voided", "standing_order_cancelled")


@pytest.fixture
def client(svc):
    return TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)


@pytest.mark.parametrize(("text", "tag"), [("נתתי צ'ק דחוי ל-1.12", "postdated_check"),
                                         ("שילמתי בצ'ק שביטלתי", "check_voided"),
                                         ("ההוראת קבע בוטלה", "standing_order_cancelled")])
def test_tag_reaches_card(client, text, tag):
    assert set(TAGS) <= set(_CARD_TAGS)
    _inbound(client, text)
    c = [d for d in client.get("/conversation/drafts").json() if d["customer_id"] == 1][-1]
    assert tag in c["tags"] and not (set(TAGS) - {tag}) & set(c["tags"]), c


def test_plain_paid_has_none(client):
    _inbound(client, "שילמתי")
    c = [d for d in client.get("/conversation/drafts").json() if d["customer_id"] == 1][-1]
    assert not set(TAGS) & set(c["tags"]), c
