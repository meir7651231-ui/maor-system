"""מבקר סבב 391 · FFFFF 🟡: `messages.payload` שאינו אובייקט ⇒ bounce / תלונת ספאם נופלים (§30א).

`app/service.py` → `_email_complaint` / `_email_bounce`: `json.loads(row["payload"]).get("to")` בתוך
`except ValueError` בלבד. payload תקין-JSON שאינו dict (`[1]`, `5`, `"x"`, ובפייתון 3.13 גם `[`×5000) ⇒
AttributeError ⇒ `email_webhook` משחרר את המפתח ומעלה ⇒ 500 בכל ניסיון חוזר ⇒ «סומן כספאם» (סירוב, 30א) לא
נקלט והמיילים ממשיכים; bounce קבוע לא נרשם. (שתי נקודות אחרות באותו קובץ — `_late_delivered`, ~5387 — כבר
תופסות AttributeError / בודקות isinstance.) מודל האיום כמו 599–603: שורה שנערכה ידנית / שחזור חלקי.
"""
from __future__ import annotations

from datetime import timedelta

import pytest

DANA_MAIL = "c1@example.com"


def _sent_mail(svc, clock):
    svc.sync()
    clock.now += timedelta(days=3)
    for rid in svc.plan():
        try:
            svc.approve(rid, confirm_open=True)
        except (ValueError, PermissionError):
            pass
    svc.dispatch()
    mid = [m for m in svc.sender.sent if m["to"] == DANA_MAIL][0]["provider_message_id"]
    svc.db.x("UPDATE messages SET payload='[1]' WHERE provider_id=?", (mid,))
    return mid


def test_control_valid_payload_complaint_suppresses(svc, clock):
    svc.sync()
    clock.now += timedelta(days=3)
    for rid in svc.plan():
        try:
            svc.approve(rid, confirm_open=True)
        except (ValueError, PermissionError):
            pass
    svc.dispatch()
    mid = [m for m in svc.sender.sent if m["to"] == DANA_MAIL][0]["provider_message_id"]
    out = svc._email_complaint({"message_ids": [mid], "recipient": "", "type": "abuse"})
    assert out["complaint"] == "suppressed" and svc.suppressed("email", DANA_MAIL)


@pytest.mark.xfail(strict=True, reason="FFFFF: payload שאינו dict ⇒ AttributeError בתלונת ספאם")
def test_complaint_with_non_dict_payload(svc, clock):
    mid = _sent_mail(svc, clock)
    out = svc._email_complaint({"message_ids": [mid], "recipient": "", "type": "abuse"})
    assert out["complaint"] in ("suppressed", "unverified")


@pytest.mark.xfail(strict=True, reason="FFFFF: payload שאינו dict ⇒ ה-webhook של DSN נופל")
def test_bounce_webhook_with_non_dict_payload(svc, clock):
    mid = _sent_mail(svc, clock)
    dsn = f"Final-Recipient: rfc822; {DANA_MAIL}\nStatus: 5.1.1\nOriginal-Message-ID: <{mid}>\n"
    out = svc.email_webhook("MAILER-DAEMON@mx.example", dsn, "b-391", subject="Undelivered Mail Returned to Sender")
    assert out["ok"]
