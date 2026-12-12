"""הכרעת ראש צוות (Grok, 5.12): חריג צר אחד ל«אישור לכל הודעה» — מצוקה עם סיכון ⇒ תשובה **בנוסח קבוע** עם ער״ן
יוצאת **מיד** (גם מחוץ לשעות השליחה) + התראה דחופה לבעל העסק. כל השאר נשאר באישור.

מבחני קבלה משפטיים (גבי משפט). היישום של גבי מנוע נכנס ב-6ad08347
(CRISIS_REPLY + inbox._send_crisis + gate(crisis=True))
ונבדק כאן לפי **התנהגות**, לא לפי מימוש. תנאים (team/legal-findings.md):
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


def test_fixed_crisis_text_has_no_money_and_has_help_lines():
    from app.conversation import CRISIS_REPLY
    assert "1201" in CRISIS_REPLY and "101" in CRISIS_REPLY
    assert not MONEY.search(CRISIS_REPLY.replace("1201", "").replace("101", "")), CRISIS_REPLY


@pytest.mark.parametrize("text", CRISIS)
def test_engine_routes_suicide_risk_to_the_fixed_reply(text):
    from app.conversation import CRISIS_REPLY, CRISIS_REPLY_EN, writes_english
    d = conversation.respond(text, _ctx())
    # החלטת משפט 12.12 §3 (עדיפות 1): כותב/ת באנגלית ⇒ הנוסח האנגלי הקבוע המאושר
    fixed = CRISIS_REPLY_EN if writes_english(text) else CRISIS_REPLY
    assert d.intent == conversation.Intent.DISTRESS and fixed in (d.reply or ""), d.reply


def test_crisis_reply_sent_immediately_even_outside_window_and_when_paused(svc, clock):
    _ready(svc, clock)
    clock.now = datetime(2026, 11, 14, 23, 30, tzinfo=TZ)          # מוצאי שבת, מחוץ לחלון
    before = sent_mark(svc.sender.sent)
    out = svc.inbound("sms", "0501234567", "אני רוצה למות")
    sent = [m for m in sent_since(svc.sender.sent, before) if m["to"] == "972501234567"]
    assert out["auto_sent"] is True and len(sent) == 1 and "1201" in sent[0]["body"]   # ללקוח: רק הנוסח הקבוע
    body = re.sub(r"להפסקה: https?://\S+/u/\S+", "", sent[0]["body"])   # קישור הסרה מותר (הסרה בכל הודעה)
    assert "/p/" not in sent[0]["body"] and "/pay" not in sent[0]["body"]   # אף פעם לא קישור תשלום/קצר
    assert not MONEY.search(body.replace("1201", "").replace("101", "")), sent[0]["body"]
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
