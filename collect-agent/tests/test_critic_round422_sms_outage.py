"""מבקר סבב 422 · בסיס `39b71cc2`.

✓ אימות: מנהל 651 ⇒ ZZZZZZ ✓ («זה לא המספר של החשבונית של דנה» ⇒ dispute, טלפון נשמר) · AAAAAAA ✓ («החשבונית של
דנה לא שלי, אני אחותה» ⇒ wrong_person בלי סכום).
✓ תקיפת 651: «the invoice is not mine, I'm her sister» ⇒ wrong_person; «אני דנה, החשבונית לא שלי» ⇒ dispute (בקרה).
✓ דומיין חדש · תקלת ספק SMS ארוכה (30 שעות, 019+InforU למטה): התזכורות נשארות approved ומנסות שוב; חשבונית ששולמה
בזמן התקלה ⇒ invoice_closed (לא יוצאת); הספק חוזר ב-02:00 ⇒ לא נשלח בלילה; ב-10:00 ⇒ SMS אחד בלבד ללקוח, בלי
כפילויות אחרי 36 ניסיונות כושלים (בקרה).

BBBBBBB 🟡 · `app/conversation.py` → `RX[Intent.WRONG_PERSON]` (651): «החשבונית של דנה, לא שלי — היא בחו״ל» ⇒ `unknown`
(«לא שלי» אחרי פסיק, בלי «אני אחותה») — אין השהיה; התזכורות עם השם והסכום ממשיכות לבעל הקו.

CCCCCCC 🟠 · `app/morning.py` → `_summary` / `app/service.py` → `_open_urgent_count` / `web/src/lib/draftQueue.ts` →
`replySummary` (רצועת 650 «תשובות ממתינות»): מצוקה/קטין מטלפון **משותף** (שני לקוחות) או ממספר **זר** ⇒ אין שורת
`drafts` — רק `messages.needs_owner=1` (customer_id NULL). המייל הדחוף יוצא: «פניות דחופות פתוחות עכשיו: 1» — אבל
סיכום הבוקר `urgent: 0` והרצועה ריקה ⇒ שני משטחים סותרים את המייל, ודווקא בכרטיס הרגיש ביותר (ר-6).
הצעה: `urgent`/רצועה סופרים גם `messages.needs_owner=1` עם intent דחוף (אותו מקור כמו המייל).

DDDDDDD 🟠 · `app/service.py` → `dispatch` (ענף `IntegrationError` ⇒ `send_failed` + `continue`): תקלת SMS של 30 שעות
ללקוחות SMS-בלבד ⇒ 36 רשומות `send_failed` ביומן, **אפס** הודעה לבעל העסק: אין מייל, אין כרטיס, סיכום הבוקר
`needs_owner: 0` ו-`pending_approval: 0` ⇒ «אין מה לעשות», בזמן שאף תזכורת לא יוצאת יום שלם.
הצעה: אחרי N כשלים רצופים / X שעות ⇒ כרטיס+מייל בעלים אחד (throttled), ומפתח `send_failing` בסיכום.

EEEEEEE 🟡 · `app/inbox.py` → `approve_draft` ⇒ `_drop_approved(... 'system:send_error')`: אישור תשובה בזמן התקלה ⇒
הטיוטה נסגרת `rejected` ולא ניתנת לאישור חוזר («כבר נסגרה בלי מענה») — כשהספק חוזר בעל העסק צריך להקליד מחדש
את התשובה (כולל קישור התשלום והסכום). הצעה: send_error ⇒ חזרה ל-pending_approval (או «🔁 שלח שוב» על ההודעה).
"""
from __future__ import annotations

import re
from dataclasses import replace
from datetime import timedelta

import pytest

from app.channels import sent_mark, sent_since
from app.conversation import detect
from app.integrations import IntegrationError
from app.morning import _summary
from tests.conftest import gi_doc


def _intents(t):
    return [i.value for i in detect(t)]


def _trial(svc):
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat())


def _send(svc, text):
    _trial(svc)
    svc.sync()
    svc.inbound("sms", "050-1234567", text)
    return svc.db.one("SELECT phone, opted_out, disputed FROM customers WHERE id=1")


def _sms_down(svc, st):
    real = svc.sender.send

    def send(msg):
        if msg.channel == "sms" and st["down"]:
            err = IntegrationError("019 down; inforu down")
            err.sms_provider_outage = True   # כמו DryRunSender כששני הספקים בתקלה זמנית (תיקון DDDDDDD)
            raise err
        return real(msg)
    svc.sender.send = send


def _outage(svc, fake_gi, clock, hours=30):
    for d in fake_gi.docs:
        d["client"]["emails"] = []
    _trial(svc)
    svc.sync()
    svc.plan()
    for r in svc.db.q("SELECT id FROM reminders"):
        svc.approve(r["id"])
    st = {"down": True}
    _sms_down(svc, st)
    for _ in range(hours):
        svc.dispatch()
        clock.now += timedelta(hours=1)
    return st


@pytest.mark.parametrize("text,intent", [("the invoice is not mine, I'm her sister", "wrong_person"),
                                         ("אני דנה, החשבונית לא שלי", "dispute")])
def test_651_followups_control(text, intent):
    assert intent in _intents(text)


def test_outage_retries_once_after_recovery_control(svc, fake_gi, clock):
    st = _outage(svc, fake_gi, clock)
    assert {r["status"] for r in svc.db.q("SELECT status FROM reminders")} == {"approved"}
    fake_gi.docs[0]["status"] = 2   # דנה שילמה בזמן התקלה
    clock.now += timedelta(hours=5)
    svc.sync()
    clock.now = clock.now.replace(hour=2)
    st["down"] = False
    mark = sent_mark(svc.sender.sent)
    svc.dispatch()
    assert sent_since(svc.sender.sent, mark) == []          # לילה ⇒ לא שולחים
    clock.now = clock.now.replace(hour=10)
    svc.dispatch()
    svc.dispatch()
    out = sent_since(svc.sender.sent, mark)
    assert [m["to"] for m in out] == ["972527654321"]       # רק יוסי, פעם אחת
    assert svc.db.one("SELECT block_reason FROM reminders WHERE id=1")["block_reason"] == "invoice_closed"


@pytest.mark.xfail(strict=True, reason="BBBBBBB — «של דנה, לא שלי» עם פסיק לא מזוהה")
def test_comma_not_mine_wrong_person(svc, fake_gi):
    r = _send(svc, "החשבונית של דנה, לא שלי — היא בחו״ל")
    assert r["opted_out"] or not r["phone"]


@pytest.mark.parametrize("case", ["shared", "stranger"])
# CCCCCCC נסגר (backend 5.12): כרטיסים דחופים בלי לקוח נספרים ב-_open_urgent_count — אותו מקור כמו המייל
def test_urgent_without_customer_counted(svc, fake_gi, case):
    _trial(svc)
    if case == "shared":
        fake_gi.docs[:] = [gi_doc(1), gi_doc(2, name="יוסי לוי")]
    svc.sync()
    svc.inbound("sms", "054-9999999" if case == "stranger" else "050-1234567", "אני במצוקה")
    mail = [m for m in svc.sender.sent if m["channel"] == "email" and "פנייה דחופה" in (m.get("body") or "")]
    assert mail and re.search(r"עכשיו: 1", mail[-1]["body"])   # המייל הדחוף סופר 1
    assert _summary(svc)["urgent"] >= 1


# DDDDDDD נסגר (גבי חיבורים): כרטיס + מייל לבעל העסק + באנר — tests/test_integrations_422_sms_outage.py
def test_long_outage_alerts_owner(svc, fake_gi, clock):
    _outage(svc, fake_gi, clock)
    assert svc.db.one("SELECT count(*) FROM audit WHERE action='send_failed'")[0] >= 10
    s = _summary(svc)
    owner_mail = [m for m in svc.sender.sent if m["channel"] == "email"]
    assert owner_mail or svc.db.q("SELECT 1 FROM messages WHERE needs_owner=1") or s["needs_owner"] >= 1


@pytest.mark.xfail(strict=True, reason="EEEEEEE — תשובה שנכשלה בשליחה לא ניתנת לשליחה חוזרת")
def test_send_error_reply_can_be_resent(svc, fake_gi):
    _send(svc, "איך משלמים?")
    d = svc.db.one("SELECT id FROM drafts ORDER BY id DESC LIMIT 1")["id"]
    st = {"down": True}
    _sms_down(svc, st)
    svc.inbox.approve_draft(d)
    st["down"] = False
    mark = sent_mark(svc.sender.sent)
    try:
        svc.inbox.approve_draft(d)
    except ValueError:
        pass
    assert [m for m in sent_since(svc.sender.sent, mark) if m["channel"] == "sms"]
