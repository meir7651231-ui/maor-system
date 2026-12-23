"""גבי בדיקות 23.12: אימות עיוור למבקר 760 בקאנד (b188b54a — `promised_agorot`) בניסוחים שמחוץ לבדיקת המנהל.

יתרה 1,200 ₪; ההבטחה «ביום שלישי» ⇒ 10.11, השהיה עד 11.11; הבדיקה ביום הפקיעה מול הסכום שהובטח:
- הבטחה חלקית באנגלית ששולמה בשני תשלומים שסכומם = ההבטחה ⇒ נשמרה (בלי נוסח/צ׳יפ של הבטחה שהופרה).
- הבטחה חלקית שעודכנה לסכום גבוה יותר ⇒ נבדקת מול הסכום **האחרון**; תשלום לפי הראשון בלבד ⇒ הופרה.
- אחוז / דולר (764) ⇒ לא נשמרים כשקלים (25 ₪ / 300 ₪).
"""
import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from tests.conftest import AUTH, OWNER_TOKEN
from tests.test_mgr760_backend_promised_agorot import LAPSE_LINE, _chips, _next_body, _pay, _promise


@pytest.fixture
def client(svc):
    return TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)


def test_en_partial_paid_in_two_parts_is_kept(client, svc, clock):
    assert _promise(client, "I'll send 300 on Tuesday")["promised_agorot"] == 30000
    _pay(svc, 20000)
    _pay(svc, 10000)
    assert LAPSE_LINE not in _next_body(client, svc, clock) and not _chips(client)


def test_raised_promise_checked_against_latest_amount(client, svc, clock):
    _promise(client, "אשלם 300 ביום שלישי")
    r = client.post("/inbound", json={"sender": "0501234567", "text": "בעצם אשלם 500 ביום שלישי"}).json()
    assert r["promised_agorot"] == 50000, r
    _pay(svc, 30000)
    assert LAPSE_LINE in _next_body(client, svc, clock) and _chips(client)


@pytest.mark.parametrize("text,wrong", [("I'll pay 25% on Tuesday", 2500), ("אשלם 300 דולר ביום שלישי", 30000)])
def test_percent_and_dollar_not_stored_as_shekels(client, svc, text, wrong):
    r = _promise(client, text)
    assert r.get("promised_agorot") != wrong, r
    row = svc.db.one("SELECT promised_agorot p FROM conversations WHERE customer_id=1")
    assert (row["p"] if row else None) != wrong
