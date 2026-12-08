"""הכרעת ראש צוות 8.12 (ממצא עיצוב): בהודעות לבעל העסק ובממשק אין שמות ספקי SMS (019 / InforU) — רק «ספק ה-SMS» /
«ערוץ הגיבוי». שמות הספקים נשארים ביומן השרת בלבד (`logging` gabi.sms). ה-audit **אינו** פנימי: הוא מוצג לבעל
העסק במסך «יומן פעולות» (GET /audit, web/src/lib/auditLog.ts) ⇒ גם בו בלי שמות.

היה: כרטיס+מייל ההשבתה «שני ספקי ה-SMS (019 והגיבוי InforU)» · כרטיס «הטיוטה לא נשלחה: … 019 (SMS): 019: HTTP 503»
· audit send_failed / sms_providers_failed / draft_send_error עם אותו נוסח · audit DLR עם provider='019'.
השמירה: תרחיש תקלה מלא ⇒ סריקה של כל מה שבעל העסק רואה (כרטיסים, מיילים לבעלים, /dashboard, /owner/inbox, /audit).
"""
from __future__ import annotations

import json
import logging
import re
from dataclasses import replace
from datetime import timedelta

import httpx
import pytest
from fastapi.testclient import TestClient

from app.channels import SMS_BACKUP_LABEL, SMS_PRIMARY_LABEL, DryRunSender, Message, owner_safe
from app.integrations.base import IntegrationError
from app.integrations.email import SmtpEmail
from app.integrations.sms import InforUSms, Sms019
from app.main import create_app
from tests.conftest import AUTH, OWNER_TOKEN

NAMES = re.compile(r"(?i)(?<![\w\d])(019|inforu|אינפורו)(?![\w\d])")


def _down_sender():
    return DryRunSender(
        sms=[Sms019("u", "t", "Gabi", transport=httpx.MockTransport(lambda r: httpx.Response(503))),
             InforUSms("u", "t", "Gabi", transport=httpx.MockTransport(lambda r: httpx.Response(503)))],
        email=SmtpEmail("smtp.gabi.example", 587, "", "", "owner@studio.example"),
        allow_mock_transport=True)


@pytest.mark.parametrize("raw,out", [
    ("019: HTTP 503", f"{SMS_PRIMARY_LABEL}: HTTP 503"),
    ("InforU SMS down", f"{SMS_PRIMARY_LABEL} down"),
    ("inforu: HTTP 401", f"{SMS_PRIMARY_LABEL}: HTTP 401"),
    ("ספק 019 נפל", f"ספק {SMS_PRIMARY_LABEL} נפל"),
    ("0191234567", "0191234567"),            # מספר טלפון — לא נוגעים
    ("972501019000", "972501019000"),
    ("HTTP 503", "HTTP 503"),
])
def test_owner_safe(raw, out):
    assert owner_safe(raw) == out


def test_send_error_text_uses_roles_and_keeps_names_for_log():
    with pytest.raises(IntegrationError) as e:
        _down_sender().send(Message("sms", "972500000001", "x"))
    assert not NAMES.search(str(e.value))
    assert SMS_PRIMARY_LABEL in str(e.value) and SMS_BACKUP_LABEL in str(e.value)
    assert "019" in e.value.internal_detail and "inforu" in e.value.internal_detail   # ליומן השרת


def _owner_surfaces(svc) -> dict[str, str]:
    api = TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)
    cards = [r["body"] or "" for r in svc.db.q("SELECT body FROM messages WHERE direction='system' "
                                                "OR needs_owner=1")]
    mails = [f"{m.get('subject', '')}\n{m['body']}" for m in svc.sender.sent if m.get("audience") == "owner"]
    return {"cards": "\n".join(cards), "owner_mail": "\n".join(mails),
            "dashboard": json.dumps(api.get("/dashboard").json(), ensure_ascii=False),
            "dashboard_list": json.dumps(api.get("/dashboard?view=list").json(), ensure_ascii=False),
            "owner_inbox": json.dumps(api.get("/owner/inbox").json(), ensure_ascii=False),
            "audit": json.dumps(api.get("/audit?all=1").json(), ensure_ascii=False)}


def test_full_outage_scenario_has_no_provider_names_anywhere_owner_sees(svc, fake_gi, clock, caplog):
    svc.s = replace(svc.s, trial_start=(clock().date() - timedelta(days=5)).isoformat())
    svc.sync()
    for rid in svc.plan():
        svc.approve(rid)
    svc.sender = _down_sender()
    with caplog.at_level(logging.INFO, logger="gabi.sms"):
        svc.dispatch()                                           # send_failed + sms_providers_failed
        svc.inbound("sms", "050-1234567", "איך משלמים?")           # תשובה ⇒ טיוטה ⇒ שליחה נכשלת
        d = svc.db.one("SELECT id FROM drafts ORDER BY id DESC LIMIT 1")
        if d:
            svc.inbox.approve_draft(d["id"])
        clock.now += timedelta(hours=2)
        svc.dispatch()                                           # כרטיס + מייל השבתה
    seen = _owner_surfaces(svc)
    assert svc.db.one("SELECT 1 FROM messages WHERE intent='sms_outage'")            # התרחיש באמת קרה
    assert svc.db.one("SELECT 1 FROM audit WHERE action IN ('send_failed','draft_send_error')")
    assert seen["owner_mail"]
    for where, text in seen.items():
        m = NAMES.search(text)
        assert not m, f"{where}: שם ספק «{m.group(0)}» גלוי לבעל העסק: …{text[max(0, m.start() - 60):m.end() + 40]}…"
    assert SMS_BACKUP_LABEL in seen["cards"]
    assert re.search(r"019.*inforu|inforu.*019", caplog.text, re.I | re.S)           # השמות — ביומן השרת


def test_dlr_audit_shows_role_not_name(svc):
    for prov, label in ((svc.s.sms_provider, SMS_PRIMARY_LABEL), ("inforu", SMS_BACKUP_LABEL)):
        svc.db.x("INSERT INTO messages(customer_id,direction,channel,body,provider,provider_id,created_at) "
                 "VALUES(NULL,'out','sms','x',?,?, '2026-11-01T10:00:00+02:00')", (prov, f"p-{prov}"))
        svc.delivery_report(prov, f"p-{prov}", "failed", category="account")
        row = svc.db.one("SELECT detail FROM audit WHERE action='sms_account_issue' ORDER BY id DESC LIMIT 1")
        assert json.loads(row["detail"])["provider"] == label


def test_raw_provider_error_on_draft_send_is_scrubbed(svc, fake_gi, clock):
    """שגיאה גולמית שלא עברה דרך DryRunSender (למשל ProviderError ישיר «019: HTTP 503») ⇒ עדיין בלי שם בכרטיס/audit."""
    svc.s = replace(svc.s, trial_start=(clock().date() - timedelta(days=5)).isoformat())
    svc.sync()
    svc.inbound("sms", "050-1234567", "איך משלמים?")
    d = svc.db.one("SELECT id FROM drafts ORDER BY id DESC LIMIT 1")["id"]

    def boom(_msg):
        raise IntegrationError("019: HTTP 503; InforU: HTTP 503")
    svc.sender.send = boom
    svc.inbox.approve_draft(d)
    card = svc.db.one("SELECT body FROM messages WHERE intent='send_error' ORDER BY id DESC LIMIT 1")["body"]
    audit = svc.db.one("SELECT detail FROM audit WHERE action='draft_send_error' ORDER BY id DESC LIMIT 1")["detail"]
    assert "HTTP 503" in card and not NAMES.search(card) and not NAMES.search(audit)
