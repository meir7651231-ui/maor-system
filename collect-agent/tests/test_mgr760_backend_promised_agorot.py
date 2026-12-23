"""מבקר 760 · העברה מהמנוע (29598bf2) לבקאנד: `Decision.promised_agorot` נשמר לצד promise_date.

לפני: המנוע זיהה «אשלם 500 ביום שלישי» כהבטחה על 500 ₪ מתוך 1,200 ₪, אבל הסכום לא נשמר בשום מקום — לא ב-DB,
לא בכרטיס, לא ב-audit. ביום ההבטחה הבדיקה הייתה מול **כל** היתרה: הלקוח/ה שילם/ה את ה-500 שהבטיח/ה, ועדיין
התזכורת הבאה אמרה «ציינת שתוכל/י לשלם עד 10.11» (נוסח הבטחה שהופרה) והצ׳יפ 💔 הופיע לבעלים.
אחרי: conversations.promised_agorot + drafts.promised_agorot + audit promise_said {amount, open_agorot, invoices};
בפקיעה — שולם לפחות הסכום שהובטח (מאותן חשבוניות) ⇒ pause_expired kept=true ⇒ בלי נוסח/צ׳יפ של הבטחה שפגה.
"""
import json
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from tests.conftest import AUTH, OWNER_TOKEN
from tests.test_design_promise_lapsed_signal import first_cycle

LAPSE_LINE = "ציינת שתוכל/י לשלם עד 10.11"


@pytest.fixture
def client(svc):
    return TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)


def _promise(client, text="אשלם 500 ביום שלישי"):
    ids = first_cycle(client)
    client.post(f"/reminders/{ids[0]}/approve")
    client.post("/dispatch")
    return client.post("/inbound", json={"sender": "0501234567", "text": text}).json()


def _pay(svc, agorot):
    """תשלום חלקי על חשבונית פתוחה של לקוח 1 (המקור מוריד את היתרה)."""
    inv = svc.db.one("SELECT id, amount_agorot FROM invoices WHERE customer_id=1 AND status='open' "
                     "ORDER BY amount_agorot DESC LIMIT 1")
    svc.db.x("UPDATE invoices SET amount_agorot=? WHERE id=?", (inv["amount_agorot"] - agorot, inv["id"]))


def _next_body(client, svc, clock):
    clock.now += timedelta(days=16)
    created = client.post("/plan").json()["created"]
    mine = [i for i in created if svc._invoice(svc._reminder(i)["invoice_id"])["customer_id"] == 1]
    assert mine
    return svc._reminder(mine[0])["body"]


def _chips(client):
    return [r for v in ("summary", "list")
            for r in client.get(f"/reminders?status=pending_approval&view={v}").json() if r.get("promise_lapsed")]


def test_stored_in_db_api_card_audit(client, svc):
    r = _promise(client)
    assert r["promised_agorot"] == 50000 and r["pause_until"] == "2026-11-11"
    assert svc.db.one("SELECT promised_agorot p FROM conversations WHERE customer_id=1")["p"] == 50000
    card = [d for d in client.get("/conversation/drafts").json() if d["customer_id"] == 1][-1]
    assert card["promised_agorot"] == 50000 and card["total_agorot"] == 120000
    det = json.loads(svc.db.one("SELECT detail FROM audit WHERE action='promise_said' ORDER BY id DESC")["detail"])
    assert det["amount"] == 50000 and det["open_agorot"] == 120000 and det["invoices"], det


def test_full_promise_stores_nothing(client, svc):
    r = _promise(client, "אשלם ביום שלישי")
    assert "promised_agorot" not in r
    assert svc.db.one("SELECT promised_agorot p FROM conversations WHERE customer_id=1")["p"] is None
    det = json.loads(svc.db.one("SELECT detail FROM audit WHERE action='promise_said' ORDER BY id DESC")["detail"])
    assert "amount" not in det


def test_later_full_promise_clears_amount(client, svc):
    _promise(client)
    client.post("/inbound", json={"sender": "0501234567", "text": "בעצם אשלם הכול ביום רביעי"})
    assert svc.db.one("SELECT promised_agorot p FROM conversations WHERE customer_id=1")["p"] is None


def test_kept_partial_is_not_lapsed(client, svc, clock):
    _promise(client)
    _pay(svc, 50000)
    body = _next_body(client, svc, clock)
    assert LAPSE_LINE not in body and "רק מוודאים" not in body, body
    exp = json.loads(svc.db.one("SELECT detail FROM audit WHERE action='pause_expired' ORDER BY id DESC")["detail"])
    assert exp["kept"] is True and exp["partial"] == {"amount": 50000, "paid": 50000, "kept": True}, exp
    assert not _chips(client)


def test_overpaid_partial_also_kept(client, svc, clock):
    _promise(client)
    _pay(svc, 70000)
    assert LAPSE_LINE not in _next_body(client, svc, clock)
    assert not _chips(client)


def test_short_payment_is_lapsed(client, svc, clock):
    _promise(client)
    _pay(svc, 20000)   # 200 ₪ מתוך 500 שהובטחו
    assert LAPSE_LINE in _next_body(client, svc, clock)
    exp = json.loads(svc.db.one("SELECT detail FROM audit WHERE action='pause_expired' ORDER BY id DESC")["detail"])
    assert exp["kept"] is False and exp["partial"]["paid"] == 20000
    assert _chips(client)


def test_no_payment_is_lapsed(client, svc, clock):
    _promise(client)
    assert LAPSE_LINE in _next_body(client, svc, clock)


def test_new_invoice_does_not_hide_payment(client, svc, clock):
    """תשלום של 500 + חשבונית חדשה של 500 באותה תקופה: היתרה הכוללת לא ירדה, אבל ההבטחה קוימה."""
    _promise(client)
    _pay(svc, 50000)
    svc.db.x("INSERT INTO invoices(customer_id, number, amount_agorot, due, status) "
             "SELECT customer_id, 'N-760', 50000, due, 'open' FROM invoices WHERE customer_id=1 LIMIT 1")
    _next_body(client, svc, clock)
    exp = json.loads(svc.db.one("SELECT detail FROM audit WHERE action='pause_expired' ORDER BY id DESC")["detail"])
    assert exp["kept"] is True, exp


def test_full_promise_lapse_unchanged(client, svc, clock):
    """בקרה: הבטחה על כל החוב — אותה התנהגות כמו לפני (תשלום חלקי עדיין = הבטחה שפגה)."""
    _promise(client, "אשלם ביום שלישי")
    _pay(svc, 50000)
    assert LAPSE_LINE in _next_body(client, svc, clock)
    exp = json.loads(svc.db.one("SELECT detail FROM audit WHERE action='pause_expired' ORDER BY id DESC")["detail"])
    assert "kept" not in exp


def test_old_db_gets_columns(svc):
    """DB מלפני העמודות ⇒ נוספות באתחול, והאתחול החוזר אידמפוטנטי."""
    from app.inbox import ConversationInbox
    ConversationInbox(svc, llm=None)
    with svc.db.lock:
        for t in ("drafts", "conversations"):
            svc.db.conn.execute(f"ALTER TABLE {t} DROP COLUMN promised_agorot")
    ConversationInbox(svc, llm=None)
    ConversationInbox(svc, llm=None)
    with svc.db.lock:
        for t in ("drafts", "conversations"):
            assert "promised_agorot" in {r[1] for r in svc.db.conn.execute(f"PRAGMA table_info({t})")}


@pytest.mark.parametrize("bad", [{"amount": "500"}, {"amount": 50000, "invoices": "1"},
                                 {"amount": 50000, "open_agorot": None, "invoices": [1]}])
def test_malformed_audit_falls_back(client, svc, clock, bad):
    """שורת promise_said אחרונה עם שדות לא תקינים ⇒ אין קריסה בפקיעה; נופלים לבדיקה הרגילה (בלי kept)."""
    _promise(client)
    until = svc.db.one("SELECT pause_until u FROM conversations WHERE customer_id=1")["u"]
    svc.audit("customer", "promise_said", {"customer": 1, "said": None, "until": until, **bad})
    _pay(svc, 50000)
    _next_body(client, svc, clock)
    exp = json.loads(svc.db.one("SELECT detail FROM audit WHERE action='pause_expired' ORDER BY id DESC")["detail"])
    assert "kept" not in exp
