"""הכרעת ראש צוות (Grok, 5.12): חריג צר אחד ל«אישור לכל הודעה» — מצוקה עם סיכון ⇒ תשובה **בנוסח קבוע** עם ער״ן
יוצאת **מיד** (גם מחוץ לשעות השליחה) + התראה דחופה לבעל העסק. כל השאר נשאר באישור.

אלה מבחני קבלה משפטיים (גבי משפט) ליישום של גבי מנוע. כל עוד לא נדחף: xfail(strict=True). כשהיישום ייכנס הם יעברו,
strict יכשיל ⇒ מסירים את הסימון ומאשרים. תנאים (team/legal-findings.md):
  1. רק DISTRESS. הנוסח קבוע: ער״ן 1201, בלי כסף/סכום/קישור/הבטחה/מועד.
  2. יוצא מיד גם כשהלקוח כבר מושהה-מגן (המצוקה עצמה משהה; `_protected` לא יעכב את החריג) וגם מחוץ לחלון.
  3. בעל העסק מקבל התראה דחופה; נרשם ב-audit שהחריג הופעל.
  4. שום כוונה אחרת לא קיבלה שליחה אוטומטית (מצוקה + «אשלם מחר» ⇒ עדיין רק הנוסח הקבוע).
"""
from __future__ import annotations

import re
from datetime import datetime

import pytest

from app import conversation
from app.channels import sent_mark, sent_since
from app.policy import TZ

CRISIS = ["בא לי לסיים עם הכל", "אני רוצה למות", "i want to die"]
MONEY = re.compile(r"₪|\d{3,}|https?://|קישור|לתשלום|אשלם|תשלום עד|הסדר|פריסה")
PENDING = pytest.mark.xfail(strict=True, reason="הכרעת Grok 5.12 — ממתין ליישום גבי מנוע")


def _ctx():
    from datetime import date
    return conversation.Context(today=date(2026, 12, 5), business="סטודיו מאיר", customer_name="דנה כהן",
                                invoices=(conversation.OpenInvoice("1001", 1_200_00),))


def _ready(svc, clock):
    svc.sync()
    for rid in svc.plan():
        try:
            svc.approve(rid, confirm_open=True)
        except (ValueError, PermissionError):
            pass
    svc.dispatch()


@PENDING
@pytest.mark.parametrize("text", CRISIS)
def test_engine_marks_only_the_fixed_crisis_reply_auto(text):
    d = conversation.respond(text, _ctx())
    assert d.intent == conversation.Intent.DISTRESS and d.auto_send is True
    assert "1201" in d.reply and not MONEY.search(d.reply.replace("1201", "")), d.reply


@PENDING
def test_crisis_reply_sent_immediately_even_outside_window_and_when_paused(svc, clock):
    _ready(svc, clock)
    clock.now = datetime(2026, 11, 14, 23, 30, tzinfo=TZ)          # מוצאי שבת, מחוץ לחלון
    before = sent_mark(svc.sender.sent)
    out = svc.inbound("sms", "0501234567", "אני רוצה למות")
    sent = sent_since(svc.sender.sent, before)
    assert out["auto_sent"] is True and len(sent) == 1 and "1201" in sent[0]["body"]
    assert svc.db.one("SELECT paused_reason FROM customers WHERE id=1")["paused_reason"]   # עדיין מושהה
    assert svc.db.one("SELECT 1 FROM audit WHERE action LIKE '%crisis%'")


# ─── מגנים שתקפים כבר עכשיו (לא xfail): שום כוונה אחרת לא יוצאת לבד, והחריג לא דולף לכסף ───
def test_no_other_intent_auto_sends_by_default():
    for text in ("איך משלמים?", "מי אתם?", "אשלם מחר", "טעות במספר", "הסר"):
        assert conversation.respond(text, _ctx()).auto_send is False, text


@pytest.mark.parametrize("text", ["אני רוצה למות, אבל אשלם מחר", "בא לי לסיים עם הכל. שלחו קישור לתשלום"])
def test_crisis_with_money_never_sends_money_content(text):
    d = conversation.respond(text, _ctx())
    assert d.intent == conversation.Intent.DISTRESS
    if d.auto_send:
        assert not MONEY.search((d.reply or "").replace("1201", "")), d.reply
    assert d.plan == () and d.promise_date is None
