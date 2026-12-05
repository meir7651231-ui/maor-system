"""backend · מבקר 422 · CCCCCCC (🟠, בעלות backend לפי ראש הצוות 5.12).

מצוקה/קטין מכתובת **משותפת** (שני לקוחות) או משולח **לא משויך** ⇒ אין שורת drafts, רק כרטיס ב-messages
(needs_owner=1, customer_id NULL). המייל הדחוף אמר «עכשיו: 1», סיכום הבוקר `urgent: 0`, והדשבורד לא ידע כלום —
סתירה דווקא בכרטיס הרגיש. עכשיו מקור אחד (`_open_urgent_count`) לשלושתם, והכרטיס יורד מהספירה כשבעל העסק מטפל.
"""
from __future__ import annotations

import re
from datetime import timedelta

from app.morning import _summary
from tests.conftest import gi_doc
from tests.test_critic_round422_sms_outage import _trial

SHARED, STRANGER = "050-1234567", "054-9999999"


def _setup(svc, fake_gi):
    _trial(svc)
    fake_gi.docs[:] = [gi_doc(1), gi_doc(2, name="יוסי לוי")]   # אותו טלפון לדנה וליוסי ⇒ כתובת משותפת
    svc.sync()


def _urgent_mails(svc):
    return [m["body"] for m in svc.sender.sent if m["channel"] == "email" and "פנייה דחופה" in (m.get("body") or "")]


def test_email_summary_dashboard_agree_shared_and_stranger(svc, fake_gi, clock):
    _setup(svc, fake_gi)
    svc.inbound("sms", SHARED, "אני במצוקה")
    assert re.search(r"עכשיו: 1\.", _urgent_mails(svc)[-1])
    assert _summary(svc)["urgent"] == 1
    d = svc.dashboard()["urgent_open"]
    assert d == {"total": 1, "without_customer": 1}
    assert svc.dashboard(view="list")["urgent_open"] == d
    clock.now += timedelta(hours=1)
    svc.inbound("sms", STRANGER, "אני במצוקה")
    assert _summary(svc)["urgent"] == 2
    assert svc.dashboard()["urgent_open"]["without_customer"] == 2


def test_email_does_not_double_count_its_own_card(svc, fake_gi, clock):
    """קודם: +1 קבוע לשולח לא משויך. עכשיו הכרטיס עצמו כבר בספירה ⇒ שני כרטיסים פתוחים = «2», לא «3»/«1»."""
    _setup(svc, fake_gi)
    svc.inbound("sms", STRANGER, "אני במצוקה")
    clock.now += timedelta(hours=1)          # מעבר ל-throttle של 30 דק׳
    svc.inbound("sms", "054-8888888", "אני בן 15")
    assert re.search(r"עכשיו: 2\.", _urgent_mails(svc)[-1])


def test_card_handled_drops_from_count(svc, fake_gi):
    _setup(svc, fake_gi)
    svc.inbound("sms", STRANGER, "אני במצוקה")
    mid = svc.db.one("SELECT id FROM messages WHERE intent='unknown_sender_urgent'")["id"]
    assert _summary(svc)["urgent"] == 1
    svc.owner_message_done(mid, "owner")
    assert _summary(svc)["urgent"] == 0
    assert svc.dashboard()["urgent_open"] == {"total": 0, "without_customer": 0}


def test_shared_card_assigned_counts_once(svc, fake_gi):
    """שיוך הכרטיס המשותף ללקוח ⇒ הכרטיס נסגר; אם נוצרה טיוטה דחופה — היא שנספרת, לא שניהם."""
    _setup(svc, fake_gi)
    r = svc.inbound("sms", SHARED, "אני במצוקה")
    dana = svc.db.one("SELECT id FROM customers WHERE name='דנה כהן'")["id"]
    svc.inbox.assign_shared_card(r["card_id"], dana)
    assert svc.dashboard()["urgent_open"]["without_customer"] == 0
    assert _summary(svc)["urgent"] <= 1


def test_non_urgent_unknown_sender_not_counted(svc, fake_gi):
    """בקרה: «מי זה?» משולח זר ⇒ כרטיס רגיל (unknown_sender) — לא דחוף, לא נספר."""
    _setup(svc, fake_gi)
    svc.inbound("sms", STRANGER, "מי זה?")
    assert svc.db.one("SELECT 1 FROM messages WHERE intent='unknown_sender' AND needs_owner=1")
    assert _summary(svc)["urgent"] == 0
