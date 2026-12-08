"""מבקר סבב 441 · בקרות — (א) תקיפת מנהל 685 (הסרה באנגלית): «opt out of the payment plan» / «stop by the
office» לא נתפסים כהסרה; «opt me out» / «quit texting me» כן. (ב) בקשת מחיקה/עיון באנגלית מול תזכורת מאושרת:
נרשמת בקשת DSR (30 יום) והתזכורת לא יוצאת (`awaiting_owner`) עד שבעל העסק מטפל בכרטיס. אין ממצא חדש.
"""
import pytest

from app import dsr
from app.conversation import Intent, detect
from tests.conftest import customer_sent


@pytest.mark.parametrize("text", ["opt me out of these texts", "quit texting me", "OPT-OUT",
                                  "ok stop, I'll pay friday"])
def test_control_en_opt_out_detected(text):
    assert Intent.OPT_OUT in detect(text)


@pytest.mark.parametrize("text", ["can I opt out of the payment plan and pay in full?",
                                  "I'll stop by the office tomorrow to pay", "ok stop by the store, I'll pay there",
                                  "I quit my job, can't pay now"])
def test_control_en_not_opt_out(text):
    assert Intent.OPT_OUT not in detect(text)


@pytest.mark.parametrize("text,kind", [("please delete all my personal data", "deletion"),
                                       ("I want a copy of all the information you have on me", "access")])
def test_control_en_dsr_blocks_approved_reminder(svc, clock, text, kind):
    assert kind in dsr.detect(text)
    svc.sync()
    rid = svc.plan()[0]
    svc.approve(rid)
    svc.inbound("sms", "972501234567", text)
    before = len(customer_sent(svc))
    assert svc.dispatch() == []
    assert len(customer_sent(svc)) == before
    assert [r["kind"] for r in svc.db.q("SELECT kind FROM dsr WHERE status='open'")] == [kind]
    assert svc.db.one("SELECT status FROM reminders WHERE id=?", (rid,))["status"] == "cancelled"
