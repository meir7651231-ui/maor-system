"""מנהל 756 (frontend, מ«הבא» של 755): «בדקתי — חדש תזכורות» ישירות על כרטיס בדיקת הזיכוי.

עד עכשיו הכרטיס אמר «בדקו ואז חדשו», אבל ה«חידוש» ישב בשורת הלקוח וה«טופל» בכרטיס — שתי תחנות להכרעה אחת, ו«טופל»
לבדו מסורב כל עוד הלקוח מושהה (754). עכשיו: `POST /owner/inbox/{mid}/resume-credit-review` מחדש ללקוח של הכרטיס ומוריד
את הכרטיס, **רק** כשההשהיה היא עדיין credit_review."""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from tests.conftest import AUTH, OWNER_TOKEN
from tests.test_credit_netting_and_plan_total import _admin, _doc, _svc

ROOT = Path(__file__).resolve().parents[1]


def _card(svc):
    return svc.db.one("SELECT id, customer_id FROM messages WHERE intent='credit_review' AND needs_owner=1")


@pytest.fixture
def svc(clock):
    s, mock = _svc(clock, [_doc(1)])
    _admin(mock, "/_mock/documents/doc1/credit", {"amount": 300, "link": False})
    s.sync()
    return s


def _held(svc, monkeypatch=None):
    card = _card(svc)
    assert card and svc.db.one("SELECT paused_reason p FROM customers WHERE id=?",
                               (card["customer_id"],))["p"] == "credit_review"
    return card


def test_resume_on_card_releases_hold_and_closes_card(svc, monkeypatch):
    card = _held(svc, monkeypatch)
    out = svc.resume_credit_review(card["id"], "owner")
    assert out == {"id": card["id"], "done": True, "resumed": True, "customer": card["customer_id"]}
    assert svc.db.one("SELECT paused_reason p FROM customers WHERE id=?", (card["customer_id"],))["p"] is None
    assert _card(svc) is None
    acts = [r["action"] for r in svc.db.q("SELECT action FROM audit ORDER BY id")]
    assert "resume_customer" in acts and acts[-1] == "credit_review_resumed"
    detail = json.loads(svc.db.one("SELECT detail FROM audit WHERE action='credit_review_resumed'")["detail"])
    assert detail == {"customer": card["customer_id"], "message": card["id"], "cards_closed": 1}


def test_other_hold_is_not_released_from_the_card(svc, monkeypatch):
    """ההשהיה הוחלפה בהשהיה קשה (פטירה) ⇒ הכפתור על כרטיס הזיכוי לא משחרר אותה, והכרטיס נשאר."""
    card = _held(svc, monkeypatch)
    svc.db.x("UPDATE customers SET paused_reason='deceased' WHERE id=?", (card["customer_id"],))
    with pytest.raises(ValueError, match="מצב הלקוח השתנה"):
        svc.resume_credit_review(card["id"], "owner")
    assert svc.db.one("SELECT paused_reason p FROM customers WHERE id=?", (card["customer_id"],))["p"] == "deceased"
    assert _card(svc) is not None


def test_dispute_on_top_of_credit_hold_is_not_released(svc, monkeypatch):
    card = _held(svc, monkeypatch)
    svc.db.x("UPDATE customers SET disputed=1 WHERE id=?", (card["customer_id"],))
    with pytest.raises(ValueError, match="מצב הלקוח השתנה"):
        svc.resume_credit_review(card["id"], "owner")
    c = svc.db.one("SELECT paused_reason p, disputed d FROM customers WHERE id=?", (card["customer_id"],))
    assert (c["p"], c["d"]) == ("credit_review", 1) and _card(svc) is not None


def test_already_resumed_says_so_and_done_then_works(svc, monkeypatch):
    card = _held(svc, monkeypatch)
    svc.resume_customer(card["customer_id"], "owner")
    with pytest.raises(ValueError, match="כבר חודשו"):
        svc.resume_credit_review(card["id"], "owner")
    assert svc.owner_message_done(card["id"], "owner")["done"] is True


def test_unknown_or_other_intent_card_is_404(svc, monkeypatch):
    card = _held(svc, monkeypatch)
    svc.db.x("INSERT INTO messages(customer_id,direction,channel,body,intent,needs_owner,created_at) "
             "VALUES(?,'system','owner','x','max_reminders',1,'2026-12-10T10:00:00+00:00')", (card["customer_id"],))
    other = svc.db.one("SELECT id FROM messages WHERE intent='max_reminders'")["id"]
    for mid in (other, 999999):
        with pytest.raises(KeyError):
            svc.resume_credit_review(mid, "owner")
    assert svc.db.one("SELECT paused_reason p FROM customers WHERE id=?",
                      (card["customer_id"],))["p"] == "credit_review"


def test_second_click_is_404_not_a_second_resume(svc, monkeypatch):
    card = _held(svc, monkeypatch)
    svc.resume_credit_review(card["id"], "owner")
    with pytest.raises(KeyError):
        svc.resume_credit_review(card["id"], "owner")
    assert svc.db.one("SELECT COUNT(*) n FROM audit WHERE action='credit_review_resumed'")["n"] == 1


def test_resume_customer_without_expectation_unchanged(svc, monkeypatch):
    """«חידוש» הרגיל משורת הלקוח לא השתנה: משחרר כל השהיה רכה, והכרטיס נשאר עד «טופל»."""
    card = _held(svc, monkeypatch)
    svc.resume_customer(card["customer_id"], "owner")
    assert _card(svc) is not None


def test_http_endpoint(svc):
    card = _held(svc)
    api = TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)
    r = api.post(f"/owner/inbox/{card['id']}/resume-credit-review")
    assert r.status_code == 200 and r.json()["resumed"] is True
    assert all(m["id"] != card["id"] for m in api.get("/owner/inbox").json())
    assert api.post(f"/owner/inbox/{card['id']}/resume-credit-review").status_code == 404


def test_http_changed_state_is_409_with_reason(svc):
    card = _held(svc)
    svc.db.x("UPDATE customers SET paused_reason='deceased' WHERE id=?", (card["customer_id"],))
    api = TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)
    r = api.post(f"/owner/inbox/{card['id']}/resume-credit-review")
    assert r.status_code == 409 and "מצב הלקוח השתנה" in r.json()["detail"]


def test_source_guards():
    dash = (ROOT / "web/src/pages/Dashboard.tsx").read_text(encoding="utf-8")
    assert re.search(r"notice-credit-resume[\s\S]{0,200}api\.resumeCreditReview\(n\.id\)", dash)
    assert "c.paused === 'credit_review'" in dash
    ui = (ROOT / "app/ui.html").read_text(encoding="utf-8")
    assert 'data-testid="ui-notice-credit-resume"' in ui and "/resume-credit-review" in ui
