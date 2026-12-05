"""מנהל 522 · מבקר 330ℹ️ — DLR מוקדם (לפני רשומת השליחה) ו-«נמסר» מאוחר אחרי «נכשל».

(1) הספק מדווח מסירה מהר יותר מה-INSERT שאחרי `sender.send` ⇒ `delivery_report` לא מצא שורה ⇒ `matched: False`
    והדוח נזרק (אין retry) ⇒ «ה-SMS לא נמסר» אבד בשקט. עכשיו: נשמר ב-`dlr_pending` וממומש ב-`_log_out`.
(2) «failed» ואחריו «delivered» מאותה הודעה ⇒ היה נזרק, הכרטיס «לא נמסר» נשאר פתוח. עכשיו: «נמסר» + הכרטיס של
    אותה הודעה נסגר. חסימה (201) נשארת — ההסרה לא מבוטלת והכרטיס לא נסגר.
"""
from __future__ import annotations

import inspect
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from tests.conftest import AUTH, OWNER_TOKEN

FORM = {"content-type": "application/x-www-form-urlencoded"}


@pytest.fixture
def api(svc):
    return TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)


def _dlr(svc, pid, status):
    return svc.sms_webhook_019(f"type=dlr&shipment_id={pid}&status={status}".encode())


def _cycle(api):
    api.post("/sync")
    rid = api.post("/plan").json()["created"][0]
    api.post(f"/reminders/{rid}/approve")
    assert api.post("/dispatch").json()["sent"]


def _early(svc, statuses, *, delay=None, clock=None):
    """עוטף את sender.send: אחרי שהספק קיבל את ההודעה ולפני ש-_log_out כתב אותה — מגיעים הדוחות."""
    orig = svc.sender.send
    seen = []

    def send(msg):
        mid = orig(msg)
        prov, pid = svc.sender.provider_ids[mid]
        if prov == "019" and not seen:
            for st in statuses:
                seen.append(_dlr(svc, pid, st))
            if delay is not None:
                clock.now += delay
        return mid
    svc.sender.send = send
    return seen


def _out(svc):
    return svc.db.one("SELECT * FROM messages WHERE direction='out' AND channel='sms'")


def _cards(svc, intent="sms_undelivered"):
    return svc.db.q("SELECT * FROM messages WHERE direction='system' AND intent=? AND needs_owner=1", (intent,))


def test_early_failed_is_kept_and_applied(api, svc):
    seen = _early(svc, ["undeliv"])
    _cycle(api)
    assert seen[0]["matched"] is False and seen[0]["pending"] is True
    m = _out(svc)
    assert m["delivery_status"] == "failed"
    assert len(_cards(svc)) == 1 and _cards(svc)[0]["customer_id"] == m["customer_id"]
    assert svc.db.one("SELECT COUNT(*) n FROM dlr_pending")["n"] == 0


def test_early_delivered_is_applied_without_card(api, svc):
    seen = _early(svc, ["DELIVRD"])
    _cycle(api)
    assert seen[0]["pending"] is True
    assert _out(svc)["delivery_status"] == "delivered"
    assert not _cards(svc)


def test_early_delivered_beats_early_failed_either_order(api, svc):
    _early(svc, ["DELIVRD", "undeliv"])
    _cycle(api)
    assert _out(svc)["delivery_status"] == "delivered" and not _cards(svc)


def test_early_failed_then_delivered_before_row(api, svc):
    _early(svc, ["undeliv", "DELIVRD"])
    _cycle(api)
    assert _out(svc)["delivery_status"] == "delivered" and not _cards(svc)


def test_stale_pending_is_dropped(api, svc, clock):
    _early(svc, ["undeliv"], delay=timedelta(hours=49), clock=clock)
    _cycle(api)
    assert _out(svc)["delivery_status"] == "sent" and not _cards(svc)


def test_unknown_status_is_not_stored(svc):
    assert _dlr(svc, "nope", "555") == {"ok": True, "kind": "dlr", "matched": False}
    assert svc.db.one("SELECT COUNT(*) n FROM dlr_pending")["n"] == 0


def test_pending_table_is_capped(svc, monkeypatch):
    monkeypatch.setattr(type(svc), "DLR_PENDING_MAX", 3)
    for i in range(6):
        svc.delivery_report("019", f"x{i}", "failed")
    assert svc.db.one("SELECT COUNT(*) n FROM dlr_pending")["n"] == 3


def test_late_delivered_closes_the_card(api, svc):
    _cycle(api)
    m = _out(svc)
    assert _dlr(svc, m["provider_id"], "undeliv")["status"] == "failed"
    assert len(_cards(svc)) == 1
    before = len(api.get("/owner/inbox").json())
    late = _dlr(svc, m["provider_id"], "DELIVRD")
    assert late["late"] and late["cards_closed"] == 1
    assert _out(svc)["delivery_status"] == "delivered" and not _cards(svc)
    assert len(api.get("/owner/inbox").json()) == before - 1
    assert svc.db.one("SELECT 1 FROM audit WHERE action='sms_late_delivered'")


def test_failed_after_delivered_still_sticky(api, svc):
    _cycle(api)
    m = _out(svc)
    _dlr(svc, m["provider_id"], "DELIVRD")
    out = _dlr(svc, m["provider_id"], "undeliv")
    assert out["final"] and out["status"] == "delivered" and not _cards(svc)


def test_late_delivered_keeps_blocked_card_and_suppression(api, svc):
    _cycle(api)
    m = _out(svc)
    svc.sms_webhook_019(f"type=dlr&shipment_id={m['provider_id']}&status=201".encode())
    cid = m["customer_id"]
    assert svc.db.one("SELECT opted_out FROM customers WHERE id=?", (cid,))["opted_out"] == 1
    assert len(_cards(svc)) == 1
    late = _dlr(svc, m["provider_id"], "DELIVRD")
    assert late["cards_closed"] == 0 and len(_cards(svc)) == 1
    assert svc.db.one("SELECT opted_out FROM customers WHERE id=?", (cid,))["opted_out"] == 1


def test_early_201_blacklists_like_a_late_one(api, svc):
    _early(svc, ["201"])
    _cycle(api)
    m = _out(svc)
    assert m["delivery_status"] == "failed"
    assert svc.db.one("SELECT opted_out FROM customers WHERE id=?", (m["customer_id"],))["opted_out"] == 1


def test_late_delivered_does_not_close_other_messages_cards(api, svc):
    _cycle(api)
    m = _out(svc)
    _dlr(svc, m["provider_id"], "undeliv")
    # כרטיס «לא נמסר» ישן (בלי payload) של אותו לקוח — לא שייך להודעה הזאת ⇒ לא נסגר
    svc.db.x("INSERT INTO messages(customer_id,direction,channel,body,intent,needs_owner,created_at) "
             "VALUES(?,'system','sms','ישן','sms_undelivered',1,'2026-11-01T10:00:00+02:00')", (m["customer_id"],))
    assert _dlr(svc, m["provider_id"], "DELIVRD")["cards_closed"] == 1
    assert len(_cards(svc)) == 1


def test_source_guard():
    from app.service import CollectService
    src = inspect.getsource(CollectService._log_out)
    assert "_apply_pending_dlr" in src
    assert "dlr_pending" in inspect.getsource(CollectService.delivery_report) or \
        "_store_pending_dlr" in inspect.getsource(CollectService.delivery_report)
