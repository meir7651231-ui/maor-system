"""גבי עיצוב 24.12: שני צ׳יפים להבטחות שהכרטיס הציג כ«הבטיח/ה לשלם» רגיל.

שארית 947 (ח): «אשלם אחרי 15.11» ⇒ `promise_after_date` (השהיה עד יום אחרי המועד, «עד מתי?») — אין תאריך סופי.
מנהל 976/979: «אשלם אם תשלחו חשבונית מתוקנת» (הבטחה) / «אשלם ביום חמישי רק אם תתקנו את הסכום» (מחלוקת) ⇒
`conditional_promise` — הכדור אצל בעל העסק. שתיהן לא הגיעו לכרטיס (`_CARD_TAGS`) ⇒ עכשיו כן.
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


def _card(client, text):
    _inbound(client, text)
    return [d for d in client.get("/conversation/drafts").json() if d["customer_id"] == 1][-1]


def test_allowlisted():
    assert {"promise_after_date", "conditional_promise"} <= set(_CARD_TAGS)


@pytest.mark.parametrize("text", ["אשלם אחרי 15.11", "אשלם לאחר 20/11", "I'll pay after the 15th"])
def test_after_date_card(client, text):
    c = _card(client, text)
    assert "promise_after_date" in c["tags"] and "conditional_promise" not in c["tags"], c


@pytest.mark.parametrize("text,intent", [("אשלם אם תשלחו לי חשבונית מתוקנת", "promise"),
                                         ("אשלם ביום חמישי רק אם תתקנו את הסכום", "dispute")])
def test_conditional_card(client, text, intent):
    c = _card(client, text)
    assert "conditional_promise" in c["tags"] and c["intent"] == intent and "רק בתנאי" in c["owner_summary"], c


@pytest.mark.parametrize("text", ["אשלם ביום חמישי", "אשלם מחר"])
def test_plain_promise_no_chips(client, text):
    c = _card(client, text)
    assert not {"promise_after_date", "conditional_promise"} & set(c["tags"]), c
