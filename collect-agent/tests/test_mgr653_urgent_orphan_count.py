"""מנהל 653 (מבקר 422 · CCCCCCC): מצוקה/קטין מטלפון משותף או ממספר זר ⇒ כרטיס `messages` בלי טיוטה.
המייל הדחוף אמר «עכשיו: 1» (תוספת +1 קבועה), סיכום הבוקר `urgent: 0` — סתירה בכרטיס הרגיש ביותר.
עכשיו `_open_urgent_count` סופר גם כרטיסים פתוחים בלי לקוח; המייל, הסיכום והרצועה במסך מאותו מקור."""
from __future__ import annotations

import re
from dataclasses import replace
from datetime import timedelta

from app.morning import _summary
from tests.conftest import gi_doc


def _trial(svc):
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat())


def _urgent_mails(svc):
    return [m for m in svc.sender.sent if m["channel"] == "email" and "פנייה דחופה" in (m.get("body") or "")]


def test_stranger_card_counted_until_done(svc, fake_gi):
    _trial(svc)
    svc.sync()
    svc.inbound("sms", "054-9999999", "אני במצוקה")
    assert _summary(svc)["urgent"] == 1
    mid = svc.db.one("SELECT id FROM messages WHERE intent='unknown_sender_urgent'")["id"]
    svc.owner_message_done(mid, "owner")
    assert _summary(svc)["urgent"] == 0          # «טופל» ⇒ יורד


def test_non_urgent_stranger_not_counted(svc, fake_gi):
    _trial(svc)
    svc.sync()
    svc.inbound("sms", "054-9999999", "מי זה?")
    assert _summary(svc)["urgent"] == 0


def test_email_count_not_doubled(svc, fake_gi, clock):
    """קודם: +1 קבוע ⇒ אחרי הכרטיס נכתב ל-DB היה נספר פעמיים; עכשיו המייל = הסיכום."""
    _trial(svc)
    fake_gi.docs[:] = [gi_doc(1), gi_doc(2, name="יוסי לוי")]
    svc.sync()
    svc.inbound("sms", "050-1234567", "אני במצוקה")
    body = _urgent_mails(svc)[-1]["body"]
    assert re.search(r"עכשיו: 1\b", body)
    assert _summary(svc)["urgent"] == 1


def test_second_stranger_counts_both(svc, fake_gi, clock):
    _trial(svc)
    svc.sync()
    svc.inbound("sms", "054-9999999", "אני במצוקה")
    clock.now += timedelta(hours=1)
    svc.inbound("sms", "054-8888888", "אני בן 15")
    mails = _urgent_mails(svc)
    assert re.search(r"עכשיו: 2\b", mails[-1]["body"])
    assert _summary(svc)["urgent"] == 2


def test_throttled_orphan_flushed(svc, fake_gi, clock):
    """כרטיס דחוף בלי לקוח שנבלע ב-throttle ⇒ מייל השלמה ב-dispatch אחרי 30 דק׳ (כמו טיוטה דחופה)."""
    _trial(svc)
    svc.sync()
    svc.inbound("sms", "054-9999999", "אני במצוקה")
    clock.now += timedelta(minutes=5)
    svc.inbound("sms", "054-8888888", "אני בן 15")          # throttled
    n = len(_urgent_mails(svc))
    clock.now += timedelta(minutes=40)
    assert svc._flush_urgent_owner_email() == "sent"
    assert len(_urgent_mails(svc)) == n + 1
    assert re.search(r"עכשיו: 2\b", _urgent_mails(svc)[-1]["body"])


# ---------- DDDDDDD: תקלת ספק ממושכת ⇒ כרטיס + מייל אחד לבעל העסק ----------
from app.integrations import IntegrationError  # noqa: E402


def _approved(svc, fake_gi):
    for d in fake_gi.docs:
        d["client"]["emails"] = []
    _trial(svc)
    svc.sync()
    svc.plan()
    for r in svc.db.q("SELECT id FROM reminders"):
        svc.approve(r["id"])


def _down(svc, st):
    real = svc.sender.send

    def send(msg):
        if msg.channel == "sms" and st["down"]:
            raise IntegrationError("019 down; inforu down")
        return real(msg)
    svc.sender.send = send


def _cards(svc, open_only=True):
    rows = svc.db.q("SELECT * FROM messages WHERE intent='send_failing'")
    return [r for r in rows if r["needs_owner"] or not open_only]


def _hourly(svc, clock, hours):
    for _ in range(hours):
        if clock.now.hour > 18:                     # מחוץ לשעות ⇒ מחר 10:00 (הזמן לא חוזר אחורה)
            clock.now = (clock.now + timedelta(days=1)).replace(hour=10)
        elif clock.now.hour < 9:
            clock.now = clock.now.replace(hour=10)
        svc.dispatch()
        clock.now += timedelta(hours=1)


def test_outage_card_once_then_resolves(svc, fake_gi, clock):
    _approved(svc, fake_gi)
    st = {"down": True}
    _down(svc, st)
    mails0 = len([m for m in svc.sender.sent if m["channel"] == "email"])
    _hourly(svc, clock, 2)
    assert not _cards(svc)                          # עוד לא שעתיים — בלי רעש על תקלה רגעית
    _hourly(svc, clock, 6)
    cards = _cards(svc)
    assert len(cards) == 1 and "SMS" in cards[0]["body"]
    assert "050" not in cards[0]["body"] and "דנה" not in cards[0]["body"]   # בלי PII
    owner = [m for m in svc.sender.sent if m["channel"] == "email"][mails0:]
    assert len(owner) == 1 and "נכשלת" in owner[0]["body"]
    assert _summary(svc)["send_failing"] == ["sms"]
    _hourly(svc, clock, 5)
    assert len(_cards(svc, open_only=False)) == 1   # לא נפתח כרטיס נוסף לאותה תקלה
    st["down"] = False
    _hourly(svc, clock, 1)
    assert not _cards(svc)                          # השליחה חזרה ⇒ הכרטיס יורד
    assert _summary(svc)["send_failing"] == []


def test_done_card_not_reopened_same_outage(svc, fake_gi, clock):
    _approved(svc, fake_gi)
    _down(svc, {"down": True})
    _hourly(svc, clock, 6)
    mid = _cards(svc)[0]["id"]
    svc.owner_message_done(mid, "owner")
    _hourly(svc, clock, 4)
    assert not _cards(svc)


def test_new_outage_after_recovery_new_card(svc, fake_gi, clock):
    _approved(svc, fake_gi)
    st = {"down": True}
    _down(svc, st)
    _hourly(svc, clock, 6)
    st["down"] = False
    svc.db.x("UPDATE reminders SET status='approved', sent_at=NULL")   # תזכורות נוספות בתור
    _hourly(svc, clock, 1)
    assert not _cards(svc)
    st["down"] = True
    svc.db.x("UPDATE reminders SET status='approved', sent_at=NULL")
    svc.db.x("UPDATE customers SET last_sent_at=NULL")
    _hourly(svc, clock, 6)
    assert len(_cards(svc)) == 1 and len(_cards(svc, open_only=False)) == 2
