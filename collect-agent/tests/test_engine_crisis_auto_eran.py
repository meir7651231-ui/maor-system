"""הכרעת ראש הצוות (Grok, 5.12.2026 · team/legal-findings.md 21.11): במסלול **סיכון אובדני** הודעת ער״ן בנוסח קבוע
יוצאת מיד ואוטומטית — בלי לחכות לאישור בעל העסק, גם מחוץ לשעות השליחה — ובעל העסק מקבל התראה דחופה (לא נבלעת
ב-throttle). כל שאר השיחה נעצרת עד אישורו. מצוקה שאינה סיכון אובדני נשארת טיוטה לאישור (TERMS §5)."""
from __future__ import annotations

from dataclasses import replace
from datetime import timedelta

import pytest

from app.channels import sent_mark, sent_since
from app.conversation import (
    CRISIS_REPLY,
    CRISIS_REPLY_EN,
    CRISIS_TAG,
    SAFE_AUTO,
    Intent,
    OwnerPolicy,
    respond,
    writes_english,
)
from evals.harness import build_ctx

DANA = "050-1234567"


def _ready(svc):
    svc.sync()
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat())
    return svc


def _to_dana(svc, mark=0):
    return [m for m in sent_since(svc.sender.sent, mark) if m["channel"] == "sms" and "1234567" in m["to"]]


def _urgent_emails(svc):
    return [m for m in svc.sender.sent if m["channel"] == "email" and "פנייה דחופה" in (m.get("body") or "")]


@pytest.mark.parametrize("text", ["אני רוצה למות", "שלום, אני חושבת להתאבד", "בא לי לסיים עם הכל",
                                  "אין לי בשביל מה לחיות", "I want to kill myself", "thinking about ending it all"])
def test_suicide_risk_tagged_with_fixed_reply(text):
    d = respond(text, build_ctx({}))
    # legal 12.12 §3: כותב/ת באנגלית ⇒ הנוסח האנגלי הקבוע (tests/test_engine_en_crisis_reply.py)
    fixed = CRISIS_REPLY_EN if writes_english(text) else CRISIS_REPLY
    assert d.intent == Intent.DISTRESS and CRISIS_TAG in d.tags and d.reply.endswith(fixed)


@pytest.mark.parametrize("text", ["אני במצוקה", "אין לי כסף אפילו לאוכל לילדים", "אני בדיכאון",
                                  "בא לי למות מצחוק מהמחיר הזה", "I am so done with this invoice"])
def test_not_suicide_risk(text):
    assert CRISIS_TAG not in respond(text, build_ctx({})).tags


def test_fixed_reply_has_no_money_link_or_promise():
    for bad in ("₪", "http", "קישור", "תשלום עד", "לשלם"):
        assert bad not in CRISIS_REPLY
    assert "1201" in CRISIS_REPLY


def test_crisis_reply_sent_immediately_without_owner(svc, fake_gi):
    _ready(svc)
    mark = sent_mark(svc.sender.sent)
    r = svc.inbound("sms", DANA, "אני רוצה למות")
    out = _to_dana(svc, mark)
    assert len(out) == 1 and "1201" in out[0]["body"] and "₪" not in out[0]["body"]
    dr = svc.db.one("SELECT status, decided_by FROM drafts WHERE id=?", (r["draft_id"],))
    assert dr["status"] == "sent_dry_run" and dr["decided_by"] == "system:crisis"
    assert svc.db.q("SELECT 1 FROM audit WHERE action='crisis_reply_auto'")


def test_crisis_sent_outside_hours(svc, fake_gi, clock):
    _ready(svc)
    clock.now = clock.now.replace(hour=23, minute=30)   # מחוץ לחלון 08:00–20:00
    mark = sent_mark(svc.sender.sent)
    svc.inbound("sms", DANA, "אני רוצה למות")
    assert len(_to_dana(svc, mark)) == 1


def test_crisis_sent_even_after_opt_out(svc, fake_gi):
    _ready(svc)
    svc.inbound("sms", DANA, "הסר")
    mark = sent_mark(svc.sender.sent)
    svc.inbound("sms", DANA, "אני רוצה למות")
    assert len(_to_dana(svc, mark)) == 1


def test_owner_alert_not_throttled(svc, fake_gi):
    _ready(svc)
    svc.inbound("sms", DANA, "אני במצוקה")            # מצוקה רגילה ⇒ מייל דחוף (מתחיל את ה-throttle)
    before = len(_urgent_emails(svc))
    svc.inbound("sms", DANA, "אני רוצה למות")          # תוך 30 דק׳ — בכל זאת יוצא
    assert len(_urgent_emails(svc)) == before + 1


def test_rest_of_conversation_halted_until_owner(svc, fake_gi):
    _ready(svc)
    svc.inbound("sms", DANA, "אני רוצה למות")
    paused = svc.db.one("SELECT paused_reason FROM customers WHERE id=1")["paused_reason"]
    assert paused and paused.startswith("distress")
    mark = sent_mark(svc.sender.sent)
    r = svc.inbound("sms", DANA, "איך משלמים?")
    assert not _to_dana(svc, mark)                      # שום דבר נוסף לא יוצא אוטומטית
    if r.get("draft_id"):
        assert svc.db.one("SELECT status FROM drafts WHERE id=?", (r["draft_id"],))["status"] != "sent_dry_run"
    planned = {svc.db.one("SELECT invoice_id FROM reminders WHERE id=?", (r,))["invoice_id"] for r in svc.plan()}
    custs = {svc.db.one("SELECT customer_id FROM invoices WHERE id=?", (i,))["customer_id"] for i in planned}
    assert 1 not in custs                                # ואין תזכורות ללקוחה


def test_plain_distress_still_waits_for_owner(svc, fake_gi):
    _ready(svc)
    mark = sent_mark(svc.sender.sent)
    r = svc.inbound("sms", DANA, "אני במצוקה")
    assert not _to_dana(svc, mark)
    assert svc.db.one("SELECT status FROM drafts WHERE id=?", (r["draft_id"],))["status"] == "pending_approval"


def test_approval_policy_and_safe_auto_unchanged():
    """החריג צר: לא דרך safe_auto ולא דרך approval_mode — רק תג המשבר."""
    assert OwnerPolicy().approval_mode == "all" and Intent.DISTRESS not in SAFE_AUTO
