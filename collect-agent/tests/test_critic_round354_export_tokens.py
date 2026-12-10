"""מבקר סבב 354: ייצוא נתונים — ייצוא לקוח (בקשת עיון, סעיף 13) וייצוא עסקי מלא (TERMS §9).

נבדק [מאומת]:
  ✓ מנהל 552 (הסדר «הושלם» בסנכרון/בקובץ) — 20 המסעות ירוקים.
  ✓ ייצוא לקוח: customer בלי unsub_token/blocked_phone/blocked_email; SMS שנשלח ⇒
    בלי טוקן חי (הסרה דרך /p/); אין מפתחות webhook / totp / password בשום ייצוא; ייצוא עסקי — 11 טבלאות, בלי users /
    link_tokens / orbit_links / כספת; reminders/messages בלי payload; drafts בלי to_addr.
  ℹ️ short_code (קוד /p/) מופיע בייצוא (invoices.*, גוף ההודעות) — חושף רק עמוד תשלום עם סכום/שם עסק, לבעלים/ללקוח עצמו.
  🟡 PPP · app/service.py → customer_data_export / business_export (+ טיוטות ב-app/inbox.py):
    **טיוטת תשובה שממתינה לאישור** («אשלם מחר» ⇒ «…להפסקה: https://…/u/<token>») נשמרת עם טוקן הסרה **חי**
    (has_unsub_token ⇒ True), והוא יוצא כמו שהוא בייצוא הלקוח ובייצוא העסקי —
    בעוד ההערה בייצוא אומרת «מפתחות גישה… אינם כלולים», ותזכורות שנשלחו כבר
    מוסוות (redact_tokens, critic סבב 6). מי שמחזיק בקובץ יכול להסיר את הלקוח מהתזכורות.
"""
from __future__ import annotations

import json
import re


def _setup(svc):
    svc.sync()
    svc.plan()
    rid = svc.db.q("SELECT id FROM reminders ORDER BY id")[0]["id"]
    svc.approve(rid)
    svc.dispatch()
    svc.inbound("sms", "050-1234567", "אשלם מחר")


def _live_tokens(svc, data):
    s = json.dumps(data, ensure_ascii=False)
    return [t for t in re.findall(r"/u/([A-Za-z0-9_-]{10,})", s) if svc.has_unsub_token(t)]


def test_export_controls(svc, fake_gi):
    _setup(svc)
    c = svc.customer_data_export(1)
    assert "unsub_token" not in c["customer"] and "blocked_phone" not in c["customer"]
    sent = [r for r in c["reminders"] if r["status"] == "sent_dry_run"]
    assert sent and _live_tokens(svc, sent) == []
    b = svc.business_export()
    assert {"link_tokens", "orbit_links"}.isdisjoint(b)
    # מנהל 749 (מבקר 493): הצוות כלול בייצוא — בלי שדות הסוד
    assert all({"pw_hash", "totp_secret"}.isdisjoint(u) for u in b["users"])
    assert all("payload" not in r for r in b["messages"]) and all("to_addr" not in r for r in b["drafts"])
    s = json.dumps(b, ensure_ascii=False)
    assert not re.search(r'"(?:totp_secret|password_hash)"', s)


def test_customer_export_no_live_unsub_token(svc, fake_gi):
    _setup(svc)
    assert _live_tokens(svc, svc.customer_data_export(1)) == []


def test_business_export_no_live_unsub_token(svc, fake_gi):
    _setup(svc)
    assert _live_tokens(svc, svc.business_export()) == []


def test_pending_draft_keeps_live_link_in_db(svc, fake_gi):
    """מנהל 553: ההסוואה רק בקובץ — הטיוטה ב-DB שומרת קישור הסרה עובד (הלקוח צריך אותו כשתישלח)."""
    _setup(svc)
    svc.customer_data_export(1)
    svc.business_export()
    bodies = " ".join(r["body"] or "" for r in svc.db.q("SELECT body FROM drafts"))
    live = [t for t in re.findall(r"/u/([A-Za-z0-9_-]{10,})", bodies) if svc.has_unsub_token(t)]
    assert live, "הטיוטה חייבת להמשיך לשאת טוקן חי"
