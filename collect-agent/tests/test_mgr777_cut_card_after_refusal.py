"""מנהל 777 (מבקר 516 · PPPPPPPPPP, תוקף 775): קריאה איטית לספק ⇒ `_recover_stuck_*` פותח כרטיס «שליחה נקטעה
באמצע» עם «נמסר לספק: הודעת SMS — בלי אישור שיצא». אחר כך הקריאה חוזרת **בלי** שההודעה יצאה, שורת ה«בדרך»
נמחקת — והכרטיס המשיך לשלוח את בעל העסק לחפש ביומן של הספק הודעה שלא יצאה.

עכשיו, כשהשליחה חוזרת אחרי שהכרטיס נפתח:
  · הספק סירב (IntegrationError) ⇒ הכרטיס: «…ספק השליחה סירב לקבל את ההודעה — היא לא יצאה ללקוח».
  · תשובה שנכשלה בשגיאה אחרת ⇒ אין עוד רישום שנמסרה ⇒ הכרטיס חוזר לנוסח הכללי של 774, בלי «נמסר לספק».
  · ההבטחה «לא תישלח שוב אוטומטית» נשארת בכרטיס, והמצב נשאר send_unknown (471) — אין שליחה אוטומטית.
  · נפילה אמיתית (שורת «בדרך» נשארה) ⇒ הכרטיס של 775 לא משתנה. כרטיס שבעל העסק כבר סגר ⇒ לא נוגעים.
"""
from __future__ import annotations

from datetime import datetime, timedelta

from app.integrations.base import IntegrationError
from app.policy import TZ
from tests.test_mgr775_out_pending_before_provider_call import PENDING, _approved, _rows
from tests.test_no_silent_draft_drop import _approved_reply_at_night, api  # noqa: F401 — fixture


def _card(svc, key):
    return svc.db.one("SELECT body, needs_owner FROM messages WHERE message_id=? AND intent='send_unknown'", (key,))


def _slow_reminder(svc, clock, exc, *, close_card=False):
    rid = _approved(svc)
    real, seen = svc.sender.send, []

    def send(msg):
        if not seen:
            svc._recover_stuck_sends(clock.now + timedelta(minutes=31))
            seen.append(_card(svc, f"sendunk:{rid}")["body"])
            if close_card:
                svc.db.x("UPDATE messages SET needs_owner=0 WHERE message_id=?", (f"sendunk:{rid}",))
        raise exc
    svc.sender.send = send
    try:
        svc.dispatch()
    finally:
        svc.sender.send = real
    return rid, seen[0]


def test_reminder_refused_after_card_opened_says_not_sent(svc, clock):
    rid, before = _slow_reminder(svc, clock, IntegrationError("כל הספקים נכשלו"))
    assert "נמסר לספק" in before                                   # הכרטיס של 775, כפי שנפתח
    card = _card(svc, f"sendunk:{rid}")
    assert card["needs_owner"] == 1
    assert "נמסר לספק" not in card["body"] and "יומן" not in card["body"]
    assert "סירב לקבל את ההודעה" in card["body"] and "לא יצאה ללקוח" in card["body"]
    assert "לא תישלח שוב אוטומטית" in card["body"]
    assert svc._reminder(rid)["status"] == "send_unknown" and _rows(svc, PENDING) == []
    assert svc.dispatch() == []                                     # וההבטחה נשמרת
    assert svc.db.one("SELECT COUNT(*) n FROM audit WHERE action='send_unknown_not_sent'")["n"] == 1


def test_card_the_owner_already_closed_is_left_alone(svc, clock):
    rid, before = _slow_reminder(svc, clock, IntegrationError("כל הספקים נכשלו"), close_card=True)
    card = _card(svc, f"sendunk:{rid}")
    assert card["needs_owner"] == 0 and card["body"] == before
    assert svc.db.one("SELECT COUNT(*) n FROM audit WHERE action='send_unknown_not_sent'")["n"] == 0


def test_real_crash_card_keeps_the_775_claim(svc, clock):
    """הספק קיבל והתהליך נפל ⇒ שורת ה«בדרך» נשארת ⇒ «נמסר לספק» נכון — העוזר לא מוחק אותו."""
    rid = _approved(svc)
    svc._claim_reminder(rid)
    cid = svc._invoice(svc._reminder(rid)["invoice_id"])["customer_id"]
    svc.db.x("INSERT INTO messages(customer_id,direction,channel,body,message_id,created_at) "
             "VALUES(?,?,'sms','x',?,?)", (cid, PENDING, f"sendref:r{rid}", clock.now.isoformat()))
    svc._recover_stuck_sends(clock.now + timedelta(minutes=31))
    before = _card(svc, f"sendunk:{rid}")["body"]
    assert "נמסר לספק" in before
    svc._send_cut_card_refused(f"sendunk:{rid}", f"sendref:r{rid}", "אחר", {"reminder": rid})
    assert _card(svc, f"sendunk:{rid}")["body"] == before


def _slow_draft(api, svc, clock, exc):  # noqa: F811
    did = _approved_reply_at_night(api, svc, clock)
    clock.now = datetime(2026, 11, 9, 9, 0, tzinfo=TZ)
    real, seen = svc.sender.send, []

    def send(msg):
        clock.now += timedelta(minutes=31)
        svc.inbox._recover_stuck_drafts()
        seen.append(_card(svc, f"sendunk-draft:{did}")["body"])
        raise exc
    svc.sender.send = send
    try:
        assert svc.inbox._try_send(did) is False
    finally:
        svc.sender.send = real
    assert "נמסר לספק" in seen[0]
    assert svc.db.one("SELECT status FROM drafts WHERE id=?", (did,))["status"] == "send_unknown"
    assert [m for m in _rows(svc, PENDING) if m["message_id"] == f"sendref:d{did}"] == []
    return _card(svc, f"sendunk-draft:{did}")


def test_draft_refused_after_card_opened_says_not_sent(api, svc, clock):  # noqa: F811
    card = _slow_draft(api, svc, clock, IntegrationError("ארוך מדי"))
    assert card["needs_owner"] == 1 and "נמסר לספק" not in card["body"]
    assert "סירב לקבל את ההודעה" in card["body"] and "לא תישלח שוב אוטומטית" in card["body"]


def test_draft_other_error_after_card_opened_drops_the_claim_only(api, svc, clock):  # noqa: F811
    card = _slow_draft(api, svc, clock, RuntimeError("boom"))
    assert card["needs_owner"] == 1 and "נמסר לספק" not in card["body"]
    assert "סירב" not in card["body"]                               # לא ידוע שהספק סירב ⇒ לא טוענים
    assert "ייתכן שהיא יצאה" in card["body"] and "ספק ה-SMS/המייל" in card["body"]
