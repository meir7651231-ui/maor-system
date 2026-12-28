"""R5/H3 בתשובות (המשך 33af809a): תשובת SMS שבעל העסק אישר, כשהשם עוד לא אומת אצל ספק ה-SMS.

היה: השער החזיר `sms_sender_unverified` ⇒ הטיוטה נדחתה עם «השליחה נחסמה בשער השליחה» (בלי סיבה, בלי מעבר למייל).
עכשיו (הכרעת Grok 25.12 — «fallback אוטומטי למייל אם יש מייל תקין, ואם אין — כרטיס לבעלים»):
  • יש מייל תקין + Reply-To + שער מייל פתוח ⇒ **אותה תשובה** יוצאת במייל. אפס פניות ל-019/InforU.
  • אין ⇒ נדחית + כרטיס עם הסיבה (בלי שם ספק — הכרעה 8.12).
  • **לא** למי שביקש להפסיק (אישור הסרה / הוסר / «אל תפנו אליי»): §2א — האישור באותו ערוץ, לא פנייה בערוץ חדש.
MockTransport ל-019/InforU ו-factory מדומה ל-SMTP; כל פנייה לספק נספרת בשכבת התעבורה."""
from __future__ import annotations

import pytest

from app import inbox, service
from tests.test_r5_sms_sender_verified import _env, _sms_hits

pytestmark = pytest.mark.sender_unverified

PHONE = "050-1234567"
ASK = "אפשר לפרוס לשלושה תשלומים?"   # ⇒ טיוטת הצעת פריסה ב-SMS שממתינה לאישור


@pytest.fixture(autouse=True)
def _verified_at_start(svc):
    svc.mark_sender_verified("StudioMeir")


def _approve_all(svc, api):
    for d in svc.db.q("SELECT id FROM drafts WHERE status IN ('pending_approval','needs_owner')"):
        api.post(f"/conversation/drafts/{d['id']}/approve")


def _draft(svc):
    return svc.db.one("SELECT * FROM drafts WHERE intent='plan_request' ORDER BY id DESC")


def _to_customer_email(net, since=0):
    return [h for h in net.to_customer(since) if h[0] == "smtp"]


def test_constant_matches_service():
    assert inbox._SENDER_UNVERIFIED == service.SENDER_UNVERIFIED


def test_control_verified_reply_goes_by_sms(svc, fake_gi, clock):
    api, net = _env(svc, fake_gi)
    svc.inbound("sms", PHONE, ASK)
    _approve_all(svc, api)
    assert [h[0] for h in _sms_hits(net)] == ["019"] and _to_customer_email(net) == []
    assert _draft(svc)["status"] == "sent_dry_run"


def test_unverified_reply_falls_back_to_email(svc, fake_gi, clock):
    api, net = _env(svc, fake_gi)
    svc.mark_sender_verified(None)
    svc.inbound("sms", PHONE, ASK)
    d = _draft(svc)
    assert d["channel"] == "sms"
    _approve_all(svc, api)
    assert _sms_hits(net) == []
    got = _to_customer_email(net)
    assert [h[1] for h in got] == ["c1@example.com"]
    assert "400 ₪" in got[0][2]                           # אותה תשובה שאושרה
    assert _draft(svc)["status"] == "sent_dry_run"
    out = svc.db.one("SELECT channel FROM messages WHERE direction='out' ORDER BY id DESC")
    assert out["channel"] == "email"
    assert svc.db.one("SELECT 1 FROM audit WHERE action='draft_sms_sender_fallback_email'")


def test_unverified_reply_without_email_is_dropped_with_clear_card(svc, fake_gi, clock):
    api, net = _env(svc, fake_gi, email=False)
    svc.mark_sender_verified(None)
    svc.inbound("sms", PHONE, ASK)
    _approve_all(svc, api)
    assert net.to_customer(0) == []
    assert _draft(svc)["status"] == "rejected"
    card = svc.db.one("SELECT body FROM messages WHERE intent='draft_not_sent' AND needs_owner=1")
    assert card and "שם השולח ב-SMS עוד לא אומת (או שנדחה)" in card["body"]
    assert "בשער השליחה" not in card["body"]               # לא הנוסח הכללי
    assert not any(p in card["body"] for p in ("019", "InforU", "inforu"))


def test_no_fallback_without_reply_to(svc, fake_gi, clock):
    api, net = _env(svc, fake_gi)
    svc.mark_sender_verified(None)
    svc.s = svc.s.__class__(**{**svc.s.__dict__, "email_reply_to": ""})
    svc.inbound("sms", PHONE, ASK)
    _approve_all(svc, api)
    assert net.to_customer(0) == [] and _draft(svc)["status"] == "rejected"


@pytest.mark.parametrize("text", ["הסר", "אני מעדיפה שלא תפנו אליי"])
def test_stop_requests_never_cross_to_email(svc, fake_gi, clock, text):
    """§2א: מי שביקש להפסיק ב-SMS לא מקבל מייל — גם לא אישור, גם לא תשובה שבעל העסק אישר אחר כך."""
    api, net = _env(svc, fake_gi)
    svc.mark_sender_verified(None)
    svc.inbound("sms", PHONE, ASK)
    svc.inbound("sms", PHONE, text)
    _approve_all(svc, api)
    api.post("/conversation/flush")
    assert _sms_hits(net) == [] and _to_customer_email(net) == []


def test_opt_out_ack_draft_never_crosses(svc, fake_gi, clock):
    """אישור הסרה (intent=opt_out) ⇒ אין מעבר למייל, גם כשהלקוח/ה עוד לא סומן/ה כמוסר/ת."""
    api, net = _env(svc, fake_gi)
    svc.mark_sender_verified(None)
    svc.inbound("sms", PHONE, ASK)
    d = _draft(svc)
    svc.db.x("UPDATE drafts SET intent='opt_out' WHERE id=?", (d["id"],))
    assert svc.inbox._sender_fallback_ok(svc.db.one("SELECT * FROM customers WHERE id=1"), _draft_by_id(svc, d["id"])) \
        is False


def _draft_by_id(svc, did):
    return svc.db.one("SELECT * FROM drafts WHERE id=?", (did,))


def test_no_fallback_when_email_gate_blocks(svc, fake_gi, clock):
    """המייל של הלקוח/ה הוסר (בקשת הסרה במייל בלבד) ⇒ שער המייל סגור ⇒ לא עוקפים אותו דרך ה-fallback."""
    api, net = _env(svc, fake_gi)
    svc.mark_sender_verified(None)
    svc.suppress("email", "c1@example.com", "test")
    svc.inbound("sms", PHONE, ASK)
    _approve_all(svc, api)
    assert net.to_customer(0) == [] and _draft(svc)["status"] == "rejected"
