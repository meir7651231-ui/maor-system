"""מבקר סבב 355: תקיפת מנהל 553 (PPP — טוקן הסרה חי בייצוא) + טוקנים במקומות סמוכים.

נבדק [מאומת]:
  ✓ 553 PPP: ייצוא לקוח + ייצוא עסקי ⇒ 0 טוקני הסרה חיים; /owner/inbox, /dashboard, /audit ⇒ 0. הטיוטה עדיין נשלחת
    עם קישור הסרה **עובד** אחרי אישור (has_unsub_token ⇒ True בגוף שיצא).
  ✓ אחרי שליחה: messages.body/payload ⇒ מוסווים; reminders.body ⇒ מוסווה; reminders.payload של תזכורת **ממתינה** ⇒
    טוקן חי (נחוץ לשליחה; מוסווה אחריה — critic סבב 6).
  ℹ️ /conversation/drafts מחזיר את הטוקן החי (בעל העסק/עובד/ת רואים את נוסח הטיוטה לפני אישור); /outbox (יומן dry-run
    בזיכרון) ⇒ טוקנים חיים, כמו יומן ספק.
  🟡 QQQ · app/inbox.py → approve_draft (שליחת טיוטה): אחרי שהטיוטה **נשלחה** (status=sent_dry_run) drafts.body
    נשאר עם טוקן ההסרה החי — בניגוד לתזכורות ולהודעות, שמוסוות אחרי השליחה (redact_tokens, critic סבב 6: «מי שקורא
    את ה-DB יכול להסיר כל לקוח. אחרי השליחה שומרים רק מסווה»).
"""
from __future__ import annotations

import json
import re

import pytest


def _live(svc, s):
    return [t for t in re.findall(r"/u/([A-Za-z0-9_-]{10,})", s or "") if svc.has_unsub_token(t)]


def _setup(svc):
    svc.sync()
    svc.plan()
    svc.approve(svc.db.q("SELECT id FROM reminders ORDER BY id")[0]["id"])
    svc.dispatch()
    svc.inbound("sms", "050-1234567", "אשלם מחר")
    return svc.db.one("SELECT id FROM drafts WHERE status='pending_approval'")["id"]


def test_553_exports_clean_and_draft_still_works(svc, fake_gi):
    did = _setup(svc)
    assert _live(svc, json.dumps(svc.customer_data_export(1), ensure_ascii=False)) == []
    assert _live(svc, json.dumps(svc.business_export(), ensure_ascii=False)) == []
    svc.inbox.approve_draft(did)
    out = svc.sender.sent[-1]
    body = out.get("body") if isinstance(out, dict) else getattr(out, "body", str(out))
    assert _live(svc, str(body))


def test_sent_messages_redacted(svc, fake_gi):
    svc.inbox.approve_draft(_setup(svc))
    msgs = svc.db.q("SELECT body, payload FROM messages")
    assert all(not _live(svc, r["body"]) and not _live(svc, r["payload"]) for r in msgs)
    assert all(not _live(svc, r["body"]) for r in svc.db.q("SELECT body FROM reminders"))


@pytest.mark.xfail(strict=True, reason="QQQ: טיוטה שנשלחה שומרת טוקן הסרה חי ב-drafts.body")
def test_sent_draft_body_redacted(svc, fake_gi):
    did = _setup(svc)
    svc.inbox.approve_draft(did)
    row = svc.db.one("SELECT status, body FROM drafts WHERE id=?", (did,))
    assert row["status"] == "sent_dry_run" and _live(svc, row["body"]) == []
