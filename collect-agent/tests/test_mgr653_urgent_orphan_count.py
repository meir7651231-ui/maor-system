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

