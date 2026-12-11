"""מנהל 775 (ה«לידיעה» של 774): הודעה יוצאת נרשמה ב-messages רק **אחרי** שהספק ענה. נפילת תהליך באמצע
הקריאה לספק ⇒ ההודעה אולי יצאה ואין לה שום זכר במאגר. עכשיו נרשמת שורת «בדרך» (`direction='out_pending'`)
**לפני** הקריאה לספק:
  · הספק ענה ⇒ אותה שורה הופכת לשורת 'out' הרגילה — אותם שדות כמו קודם, שורה אחת (לא שתיים).
  · הספק סירב / כל הספקים נכשלו ⇒ השורה נמחקת (לא יצאה) — בלי שאריות.
  · נפילה ⇒ השורה נשארת; כרטיס «שליחה נקטעה באמצע» אומר איזו הודעה נמסרה לספק ומתי.
שורת «בדרך» אינה 'out': מי שסופר הודעות שיצאו (השבתת SMS, «נשלח לאחרונה», ערוצי שליחה) לא רואה אותה.
"""
from __future__ import annotations

from datetime import datetime, timedelta

import pytest

from app.integrations.base import IntegrationError
from app.policy import TZ
from tests.test_no_silent_draft_drop import _approved_reply_at_night, api  # noqa: F401 — fixture

PENDING = "out_pending"


class _Crash(BaseException):
    """נפילת תהליך (kill / הפסקת חשמל). BaseException — לא נתפסת כשגיאת שליחה רגילה."""


def _rows(svc, direction):
    return [dict(r) for r in svc.db.q("SELECT * FROM messages WHERE direction=? ORDER BY id", (direction,))]


def _swap_send(svc, fn):
    real = svc.sender.send
    svc.sender.send = lambda msg: fn(real, msg)
    return real


def _approved(svc):
    svc.sync()
    rid = svc.plan()[0]
    svc.approve(rid, confirm_open=True)
    return rid


def test_row_exists_and_is_committed_before_the_provider_is_called(svc):
    rid = _approved(svc)
    seen = []

    def send(real, msg):
        seen.append(_rows(svc, PENDING))          # מה שיש במאגר ברגע הקריאה לספק
        return real(msg)
    real = _swap_send(svc, send)
    try:
        svc.dispatch()
    finally:
        svc.sender.send = real
    assert seen and all(len(s) == 1 for s in seen)            # שורת «בדרך» אחת בכל קריאה לספק
    first = seen[0][0]
    assert first["message_id"] == f"sendref:r{rid}" and first["channel"] in ("sms", "email")
    assert first["body"] and first["customer_id"]
    assert not svc.db.conn.in_transaction                      # נכתבה ל-commit, לא ממתינה בטרנזקציה


def test_success_turns_the_same_row_into_the_normal_out_row(svc):
    rid = _approved(svc)
    calls = []
    real = _swap_send(svc, lambda real, msg: (calls.append(_rows(svc, PENDING)[0]["id"]), real(msg))[1])
    try:
        svc.dispatch()
    finally:
        svc.sender.send = real
    out = _rows(svc, "out")
    assert _rows(svc, PENDING) == []                           # לא נשארת שורת «בדרך»
    assert [m["id"] for m in out] == calls                     # אותה שורה, לא שורה נוספת
    assert svc._reminder(rid)["status"] in ("sent_dry_run", "sent")
    for m in out:
        assert m["message_id"].startswith("dryrun.")           # מזהה השליחה האמיתי החליף את הסימון
        assert m["provider"] and m["provider_id"] and m["delivery_status"] == "sent"
    # ומי שמחפש לפי מזהה השליחה מוצא את הערוצים (כמו קודם)
    assert svc._sent_channels(svc._reminder(rid)["message_id"]) == sorted({m["channel"] for m in out})


def test_provider_refusal_deletes_the_row_and_reminder_is_retried(svc):
    rid = _approved(svc)

    def send(real, msg):
        raise IntegrationError("כל הספקים נכשלו")
    real = _swap_send(svc, send)
    try:
        svc.dispatch()
    finally:
        svc.sender.send = real
    assert _rows(svc, PENDING) == [] and _rows(svc, "out") == []
    assert svc._reminder(rid)["status"] == "approved"          # כמו קודם: שוחררה לסבב הבא
    svc.dispatch()                                             # הסבב הבא שולח, שורה אחת לכל הודעה
    assert _rows(svc, PENDING) == [] and len(_rows(svc, "out")) >= 1


def test_crash_mid_call_leaves_the_row_and_card_names_the_message(svc, clock):
    rid = _approved(svc)

    def send(real, msg):
        real(msg)                  # הספק קיבל
        raise _Crash               # …והתהליך נפל לפני שגבי רשמה «יצא»
    real = _swap_send(svc, send)
    try:
        with pytest.raises(_Crash):
            svc.dispatch()
    finally:
        svc.sender.send = real
    left = _rows(svc, PENDING)
    assert len(left) == 1 and left[0]["message_id"] == f"sendref:r{rid}"
    assert _rows(svc, "out") == []                             # לא נספרת כהודעה שיצאה
    assert svc.sms_outage() is None
    svc._recover_stuck_sends(clock.now + timedelta(minutes=31))
    card = svc.db.one("SELECT body FROM messages WHERE message_id=? AND intent='send_unknown'",
                      (f"sendunk:{rid}",))["body"]
    what = "הודעת SMS" if left[0]["channel"] == "sms" else "מייל"
    assert "נמסר לספק" in card and what in card and "בלי אישור שיצא" in card
    assert "לא תישלח שוב אוטומטית" in card                     # ההבטחה הקיימת נשארת
    assert svc.dispatch() == []                                # ואכן לא נשלחת שוב
    assert len(_rows(svc, PENDING)) == 1


def test_crash_between_messages_makes_no_claim(svc, clock):
    """נפילה שלא באמצע קריאה לספק (אין שורת «בדרך») ⇒ הכרטיס לא טוען מה נמסר — הנוסח הכללי בלבד."""
    rid = _approved(svc)
    assert svc._claim_reminder(rid)                            # נתפסה, והתהליך נפל לפני הקריאה הראשונה
    svc._recover_stuck_sends(clock.now + timedelta(minutes=31))
    card = svc.db.one("SELECT body FROM messages WHERE message_id=?", (f"sendunk:{rid}",))["body"]
    assert "נמסר לספק" not in card and "נקטעה באמצע" in card


def test_draft_reply_same_three_outcomes(api, svc, clock):  # noqa: F811
    did = _approved_reply_at_night(api, svc, clock)
    clock.now = datetime(2026, 11, 9, 9, 0, tzinfo=TZ)
    before = len(_rows(svc, "out"))

    def send(real, msg):
        assert [m["message_id"] for m in _rows(svc, PENDING)] == [f"sendref:d{did}"]
        real(msg)
        raise _Crash
    real = _swap_send(svc, send)
    try:
        with pytest.raises(_Crash):
            svc.inbox._try_send(did)
    finally:
        svc.sender.send = real
    assert len(_rows(svc, PENDING)) == 1 and len(_rows(svc, "out")) == before
    clock.now += timedelta(minutes=31)
    svc.inbox._recover_stuck_drafts()
    card = svc.db.one("SELECT body FROM messages WHERE message_id=?", (f"sendunk-draft:{did}",))["body"]
    assert "נמסר לספק" in card and "בלי אישור שיצא" in card


def test_draft_send_error_deletes_the_row(api, svc, clock):  # noqa: F811
    did = _approved_reply_at_night(api, svc, clock)
    clock.now = datetime(2026, 11, 9, 9, 0, tzinfo=TZ)
    before = len(_rows(svc, "out"))

    def send(real, msg):
        raise IntegrationError("ארוך מדי")
    real = _swap_send(svc, send)
    try:
        assert svc.inbox._try_send(did) is False
    finally:
        svc.sender.send = real
    assert _rows(svc, PENDING) == [] and len(_rows(svc, "out")) == before


def test_draft_success_is_one_out_row(api, svc, clock):  # noqa: F811
    did = _approved_reply_at_night(api, svc, clock)
    clock.now = datetime(2026, 11, 9, 9, 0, tzinfo=TZ)
    before = len(_rows(svc, "out"))
    assert svc.inbox._try_send(did) is True
    assert _rows(svc, PENDING) == [] and len(_rows(svc, "out")) == before + 1


def test_pending_row_keeps_no_live_unsubscribe_token(svc):
    """כמו שורת 'out': גוף ו-payload נשמרים אחרי redact_tokens — שורת «בדרך» שנשארה לא מחזיקה טוקן חי."""
    _approved(svc)
    bodies = []

    def send(real, msg):
        bodies.append(msg.body)
        raise _Crash
    real = _swap_send(svc, send)
    try:
        with pytest.raises(_Crash):
            svc.dispatch()
    finally:
        svc.sender.send = real
    from app.service import redact_tokens
    row = _rows(svc, PENDING)[0]
    assert row["body"] == redact_tokens(bodies[0]) and row["payload"] == redact_tokens(row["payload"])
    if redact_tokens(bodies[0]) != bodies[0]:
        assert row["body"] != bodies[0]
