"""מנהל 555 (מבקר 355 · QQQ): טיוטה שנשלחה ⇒ drafts.body שומר רק מסווה של טוקן ההסרה.

היה: אחרי approve_draft הטוקן החי נשאר ב-drafts.body (תזכורות והודעות כבר הוסוו אחרי שליחה — critic סבב 6),
ומי שקורא את ה-DB יכול היה להסיר את הלקוח. עכשיו: מסווה ב-DB, והקישור **שיצא** ללקוח עדיין עובד (hash ב-link_tokens).
"""
from __future__ import annotations

import re


def _tokens(s):
    return re.findall(r"/u/([A-Za-z0-9_-]{10,})", s or "")


def _sent_draft(svc):
    svc.sync()
    svc.plan()
    svc.approve(svc.db.q("SELECT id FROM reminders ORDER BY id")[0]["id"])
    svc.dispatch()
    svc.inbound("sms", "050-1234567", "אשלם מחר")
    did = svc.db.one("SELECT id FROM drafts WHERE status='pending_approval'")["id"]
    svc.inbox.approve_draft(did)
    out = svc.sender.sent[-1]
    body = out.get("body") if isinstance(out, dict) else getattr(out, "body", str(out))
    return did, str(body)


def test_db_masked_but_sent_link_still_unsubscribes(svc, fake_gi):
    did, sent = _sent_draft(svc)
    row = svc.db.one("SELECT status, body FROM drafts WHERE id=?", (did,))
    assert row["status"] == "sent_dry_run"
    assert "/u/[redacted]" in row["body"]
    assert not [t for t in _tokens(row["body"]) if svc.has_unsub_token(t)]
    live = [t for t in _tokens(sent) if svc.has_unsub_token(t)]
    assert live, "ההודעה שיצאה חייבת לשאת קישור הסרה עובד"
    assert svc.unsubscribe(live[0]) is True


def test_audit_sha_is_of_sent_body_not_mask(svc, fake_gi):
    """body_sha של draft_sent_dry_run = הגוף שאושר ויצא (כמו draft_approved), לא המסווה שנשמר אחר כך."""
    import hashlib
    import json

    did, _ = _sent_draft(svc)
    det = {r["action"]: json.loads(r["detail"]) for r in svc.db.q("SELECT action, detail FROM audit ORDER BY id")
           if r["action"] in ("draft_approved", "draft_sent_dry_run")}
    masked = svc.db.one("SELECT body FROM drafts WHERE id=?", (did,))["body"]
    assert det["draft_sent_dry_run"]["body_sha"] == det["draft_approved"]["body_sha"]
    assert det["draft_sent_dry_run"]["body_sha"] != hashlib.sha256(masked.encode()).hexdigest()[:16]
