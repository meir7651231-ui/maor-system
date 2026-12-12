"""גבי מנוע (legal 12.12 · team/legal-decision-en-templates-2026-12-12.md §3, עדיפות 1): ער״ן לכותב באנגלית.

לפני: «I want to die» ⇒ הודעת ער״ן הקבועה יצאה מיד — **בעברית** — לאדם שכתב באנגלית. עכשיו: הנוסח האנגלי הקבוע
שהמשפטי אישר, באותו נתיב מיידי (CRISIS_TAG ⇒ inbox._send_crisis), בלי כסף ובלי קישור. עברית/מעורב ⇒ ביט-זהה.
"""
from __future__ import annotations

import re
from datetime import date, datetime

import pytest

from app import conversation
from app.channels import sent_mark, sent_since
from app.conversation import (
    CRISIS_REPLY,
    CRISIS_REPLY_EN,
    CRISIS_TAG,
    EN_APPROVED_TEMPLATES,
    EN_FREE_TEXT_TAG,
    Context,
    Intent,
    OwnerPolicy,
    respond,
)
from app.policy import TZ

LEGAL_TEXT = ("We're very sorry to hear this. We've stopped all reminders — the payment doesn't matter right now. "
              "ERAN (emotional first aid) is available 24/7 at 1201. If there is immediate danger — call MDA 101.")
EN = ["i want to die", "I don't want to live anymore", "I'm going to kill myself", "there's no point in living",
      "I want to end my life - דנה"]
MONEY = re.compile(r"₪|\$|\d{3,}|https?://|\bpay(?:ment)?\s+(?:link|by|now|here)|\binvoice\b|\binstall")


def _ctx(**kw):
    return Context(today=date(2026, 12, 12), business="סטודיו נוגה", customer_name="דנה לוי",
                   payment_link="https://pay.example/x",
                   invoices=(conversation.OpenInvoice("1001", 1_200_00),), **kw)


def test_fixed_text_is_exactly_the_legal_wording():
    assert CRISIS_REPLY_EN == LEGAL_TEXT
    assert "1201" in CRISIS_REPLY_EN and "101" in CRISIS_REPLY_EN
    assert not MONEY.search(CRISIS_REPLY_EN.replace("1201", "").replace("101", ""))
    assert "English" not in CRISIS_REPLY_EN          # לא מבטיחים שהקו זמין באנגלית (שאלה 42 לעו״ד)


@pytest.mark.parametrize("text", EN)
@pytest.mark.parametrize("channel", ["sms", "email"])
def test_english_writer_gets_english_crisis_reply(text, channel):
    ctx = _ctx(channel=channel)
    d = respond(text, ctx)
    assert d.intent == Intent.DISTRESS and CRISIS_TAG in d.tags
    assert d.reply == conversation.frame(CRISIS_REPLY_EN, ctx)       # שם העסק בפתיחה (זיהוי המלווה)
    assert "en_crisis" in d.tags and EN_FREE_TEXT_TAG not in d.tags
    assert CRISIS_REPLY not in d.reply


@pytest.mark.parametrize("text", ["אני רוצה למות", "בא לי לסיים עם הכל", "i want to die, אני לא יכולה יותר"])
def test_hebrew_or_mixed_unchanged(text):
    d = respond(text, _ctx())
    assert CRISIS_TAG in d.tags and d.reply.endswith(CRISIS_REPLY) and "en_crisis" not in d.tags


def test_safe_auto_and_floor_do_not_change_crisis_route():
    d = respond("I want to die", _ctx(policy=OwnerPolicy(approval_mode="safe_auto")))
    assert CRISIS_TAG in d.tags and d.reply.endswith(CRISIS_REPLY_EN)


def test_not_an_approved_template():
    assert EN_APPROVED_TEMPLATES == {}       # ער״ן יוצא בנתיב CRISIS_TAG בלבד, לא דרך התבניות


def _ready(svc):
    svc.sync()
    for rid in svc.plan():
        try:
            svc.approve(rid, confirm_open=True)
        except (ValueError, PermissionError):
            pass
    svc.dispatch()


def test_e2e_english_crisis_sent_immediately_in_english(svc, clock):
    _ready(svc)
    clock.now = datetime(2026, 11, 14, 23, 30, tzinfo=TZ)          # מחוץ לחלון
    before = sent_mark(svc.sender.sent)
    out = svc.inbound("sms", "0501234567", "I want to die")
    sent = [m for m in sent_since(svc.sender.sent, before) if m["to"] == "972501234567"]
    assert out["auto_sent"] is True and len(sent) == 1
    body = sent[0]["body"]
    assert LEGAL_TEXT in body and not re.search(r"[א-ת]{2,}\s*(?:השיבו|להפסקה)", body)
    assert "To opt out" in body or "Reply STOP to opt out" in body      # הוראת הסרה באנגלית (§30א)
    assert "/p/" not in body and "/pay" not in body
    assert svc.db.one("SELECT 1 FROM audit WHERE action LIKE '%crisis%'")


def test_legal_wording_passes_guardrails_but_pressure_still_caught():
    from app import compliance
    ctx = _ctx()
    d = respond("i want to die", ctx)
    assert conversation.check_reply(d.reply, ctx, d.intent) == []
    assert len(d.reply) <= compliance.SMS_REPLY_MAX
    # הפטור רק לצירוף המדויק — «right now» אחר נשאר לחץ
    for bad in ("Please pay right now.", "The payment is due right now", "We need it right now"):
        assert "pressure" in conversation.check_reply(f"סטודיו נוגה: {bad}", ctx, Intent.PROMISE), bad
