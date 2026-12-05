"""מנהל 608 — שני ממצאי מבקר פתוחים:

* HHHHH 🟡 (מבקר 394): הסדר פגום (`corrupt: true`, installments=[], progress=null — מנהל 599) הוצג ב-/app כהצעה
  «0 תשלומים · ₪0» עם «✓ אישור ההצעה» פעיל, והסדר מאושר פגום נעלם בשקט מ«הסדרי תשלומים» ב-/app וב-/ui.
  עכשיו: הצעה פגומה ⇒ הודעה + כפתור כבוי; הסדר פגום ⇒ שורה «⚠ נתונים פגומים» בראש הכרטיס.
* FFFFF 🟡 (מבקר 391): `messages.payload` שאינו אובייקט / `to` שאינו מחרוזת ⇒ AttributeError בתלונת ספאם/bounce ⇒
  ה-webhook נופל ב-500 בכל ניסיון חוזר. עכשיו `_payload_to` ⇒ None ⇒ «unverified» מוסבר.
"""
from __future__ import annotations

import re
from datetime import timedelta
from pathlib import Path

import pytest

from app.service import CollectService

ROOT = Path(__file__).resolve().parents[1]
UI = (ROOT / "app/ui.html").read_text(encoding="utf-8")
DASH = (ROOT / "web/src/pages/Dashboard.tsx").read_text(encoding="utf-8")
PLANS_TS = (ROOT / "web/src/lib/plans.ts").read_text(encoding="utf-8")


@pytest.mark.parametrize("payload,want", [
    ('{"to": "Dana@Example.com"}', "dana@example.com"),
    ('[1]', None), ('5', None), ('"x"', None), ('null', None), ('{not json', None), ("[" * 5000, None),
    ('{"to": 5}', None), ('{"to": ["a@b.co"]}', None), ('{"to": {"x": 1}}', None),
    ('{}', None), (None, None), ("", None),
])
def test_payload_to(payload, want):
    assert CollectService._payload_to(payload) == want


def _sent(svc, clock, payload):
    svc.sync()
    clock.now += timedelta(days=3)
    for rid in svc.plan():
        try:
            svc.approve(rid, confirm_open=True)
        except (ValueError, PermissionError):
            pass
    svc.dispatch()
    mid = [m for m in svc.sender.sent if m["to"] == "c1@example.com"][0]["provider_message_id"]
    svc.db.x("UPDATE messages SET payload=? WHERE provider_id=?", (payload, mid))
    return mid


@pytest.mark.parametrize("payload", ['5', '"x"', '{"to": 5}', '{"to": ["c1@example.com"]}', "[" * 5000])
def test_complaint_corrupt_payload_is_unverified(svc, clock, payload):
    mid = _sent(svc, clock, payload)
    out = svc._email_complaint({"message_ids": [mid], "recipient": "", "type": "abuse"})
    assert out == {"complaint": "unverified", "reason": "no_recipient_on_record"}


@pytest.mark.parametrize("payload", ['[1]', '{"to": 5}'])
def test_bounce_webhook_corrupt_payload_ok(svc, clock, payload):
    mid = _sent(svc, clock, payload)
    dsn = f"Final-Recipient: rfc822; c1@example.com\nStatus: 5.1.1\nOriginal-Message-ID: <{mid}>\n"
    assert svc.email_webhook("MAILER-DAEMON@mx.example", dsn, f"b-608-{len(payload)}",
                             subject="Undelivered Mail Returned to Sender")["ok"]


def test_no_bare_payload_get_in_email_handlers():
    src = (ROOT / "app/service.py").read_text(encoding="utf-8")
    for fn in ("_email_complaint", "_email_bounce"):
        i = src.index(f"def {fn}(")
        body = src[i:src.index("\n    def ", i + 10)]
        assert '.get("to")' not in body, fn
        assert "_payload_to(" in body, fn


# --- HHHHH: ממשקים ---

def test_app_offer_corrupt_branch_disables_approve():
    i = DASH.index("proposed.map(")
    block = DASH[i:i + 1500]
    assert "if (p.corrupt)" in block and "PLAN_OFFER_CORRUPT" in block
    assert re.search(r"disabled=\{[^}]*corrupt", block)
    # הענף הפגום לפני חישוב הסכום — לא «0 תשלומים · ₪0»
    assert block.index("if (p.corrupt)") < block.index("installments.reduce")


def test_app_plans_card_renders_corrupt_row():
    i = DASH.index("function PlansCard")
    block = DASH[i:i + 2500]
    assert "if (!pr)" in block and 'data-corrupt="1"' in block
    assert "p.progress!" not in block   # אין הנחה ש-progress קיים


def test_lib_keeps_only_flagged_rows_without_progress():
    i = PLANS_TS.index("export function plansVisible")
    assert "p.corrupt === true" in PLANS_TS[i:i + 600]


def test_ui_plans_corrupt_row():
    i = UI.index("function plVisible")
    assert "p.corrupt===true" in UI[i:i + 600]
    j = UI.index("function drawPlans")
    assert "if(!p.progress)" in UI[j:j + 600] and "PL_CORRUPT" in UI[j:j + 600]
