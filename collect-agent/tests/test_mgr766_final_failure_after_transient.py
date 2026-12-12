"""מנהל 766 · מבקר 507 LLLLLLLLLL — כשל מסירה סופי אחרי כשל זמני (747 «מחוץ לכיסוי») לא נזרק.

747 נרשם `delivery_status='failed'` בלי כרטיס (זמני), ומאז נחשב סופי ⇒ דוח «נכשל» סופי שהגיע אחריו נענה
`final` ונזרק: בלי כרטיס «ה-SMS לא נמסר» ובלי audit. עכשיו סוג הכשל נשמר (`delivery_category`), וכשל לא-זמני
אחרי זמני מתקבל ופותח את הכרטיס. כל שאר הסדרים — כמו קודם.
"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from tests.conftest import AUTH, OWNER_TOKEN
from tests.test_mgr522_dlr_early_late import _cards, _cycle, _dlr, _early, _out


@pytest.fixture
def api(svc):
    return TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)


def _audits(svc, action="sms_undelivered"):
    return svc.db.one("SELECT COUNT(*) n FROM audit WHERE action=?", (action,))["n"]


def test_transient_is_recorded_as_transient_without_card(svc, api):
    _cycle(api)
    out = _dlr(svc, _out(svc)["provider_id"], "747")
    m = _out(svc)
    assert out["status"] == "failed" and "final" not in out
    assert m["delivery_status"] == "failed" and m["delivery_category"] == "transient"
    assert _cards(svc) == [] and _audits(svc) == 0


def test_final_after_transient_opens_one_card_and_audit(svc, api):
    _cycle(api)
    pid = _out(svc)["provider_id"]
    _dlr(svc, pid, "747")
    out = _dlr(svc, pid, "1")
    m = _out(svc)
    assert out["matched"] and out["status"] == "failed" and "final" not in out
    assert m["delivery_category"] == "recipient"
    cards = _cards(svc)
    assert len(cards) == 1 and cards[0]["customer_id"] == m["customer_id"]
    assert _audits(svc) == 1


def test_final_after_transient_is_then_sticky(svc, api):
    _cycle(api)
    pid = _out(svc)["provider_id"]
    for st in ("747", "1"):
        _dlr(svc, pid, st)
    assert _dlr(svc, pid, "4")["final"] is True          # כשל סופי שני ⇒ לא כרטיס שני
    # זמני אחרי סופי ⇒ לא מחזיר ל«זמני» (קריאה ישירה: אותו גוף webhook פעמיים נעצר כבר ב-dedupe)
    assert svc.delivery_report("019", pid, "failed", category="transient")["final"] is True
    assert len(_cards(svc)) == 1 and _audits(svc) == 1
    assert _out(svc)["delivery_category"] == "recipient"


def test_repeated_transient_stays_silent(svc, api):
    _cycle(api)
    pid = _out(svc)["provider_id"]
    _dlr(svc, pid, "747")
    assert svc.delivery_report("019", pid, "failed", category="transient")["final"] is True
    assert _cards(svc) == [] and _audits(svc) == 0


def test_delivered_after_transient_is_delivered(svc, api):
    _cycle(api)
    pid = _out(svc)["provider_id"]
    _dlr(svc, pid, "747")
    late = _dlr(svc, pid, "DELIVRD")
    m = _out(svc)
    assert late["late"] and m["delivery_status"] == "delivered" and m["delivery_category"] is None
    assert _dlr(svc, pid, "1")["final"] is True          # «נמסר» גובר: כשל אחריו לא פותח כרטיס
    assert _cards(svc) == []


def test_late_delivered_after_transient_then_final_closes_the_card(svc, api):
    _cycle(api)
    pid = _out(svc)["provider_id"]
    for st in ("747", "1"):
        _dlr(svc, pid, st)
    assert _dlr(svc, pid, "DELIVRD")["cards_closed"] == 1
    assert _cards(svc) == []


def test_direct_final_failure_unchanged(svc, api):
    _cycle(api)
    pid = _out(svc)["provider_id"]
    assert "final" not in _dlr(svc, pid, "1")
    assert svc.delivery_report("019", pid, "failed", category="recipient")["final"] is True
    assert len(_cards(svc)) == 1 and _out(svc)["delivery_category"] == "recipient"


def test_early_transient_then_final_before_row(svc, api):
    _early(svc, ["747", "1"])
    _cycle(api)
    assert len(_cards(svc)) == 1 and _out(svc)["delivery_category"] == "recipient"


def test_early_final_then_transient_before_row_keeps_final(svc, api):
    _early(svc, ["1", "747"])
    _cycle(api)
    assert len(_cards(svc)) == 1 and _out(svc)["delivery_category"] == "recipient"


def test_early_transient_alone_no_card(svc, api):
    _early(svc, ["747"])
    _cycle(api)
    assert _cards(svc) == [] and _out(svc)["delivery_category"] == "transient"


def test_column_added_to_existing_db(svc):
    cols = {r[1] for r in svc.db.conn.execute("PRAGMA table_info(messages)")}
    assert "delivery_category" in cols
