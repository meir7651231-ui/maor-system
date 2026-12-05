"""מבקר סבב 421 · בסיס `c32bdea1`.

✓ אימות: מנהל 649 ⇒ XXXXXX ✓ (מספר-מסמך + «אני לא דנה» / «לא שייך לחשבון של דנה» ⇒ wrong_person) · YYYYYY ✓.
✓ תקיפת 649: «החשבונית לא שלי, אני דנה אבל לא הזמנתי» / «אני דנה, זה לא המספר של החשבונית שלי» ⇒ dispute ✓;
«אני לא דנה, אני הבת שלה — מה החוב?» ⇒ wrong_person, התשובה בלי סכום ✓.
✓ תקיפת 648 (סיכום הבוקר): טיוטה שנדחתה/נשלחה לא נספרת ב-`replies_to_approve`/`urgent`; `urgent` ≡
`_open_urgent_count()`; בלי שם/טלפון/סכום (בקרה).
✓ דומיין חדש · ריבוי משתמשים על אותו כרטיס: אישור כפול של אותה טיוטה ⇒ השני נדחה, הודעה אחת יוצאת; יתרה
שהשתנתה בזמן שהטיוטה פתוחה (גם עם גוף ערוך בלי סכום) ⇒ `system:amount_changed`, אף SMS לא יוצא (בקרה).

ZZZZZZ 🟠 · `app/conversation.py` → תוספת 649 («של <שם הלקוח>» ⇒ wrong_person): זיהוי-יתר — «זה לא המספר של
החשבונית של דנה» (מחלוקת על מספר המסמך, אולי מהלקוחה עצמה) ⇒ wrong_person ⇒ הטלפון נמחק והלקוחה מוסרת; וגם
«isn't her number on the invoice wrong?» ⇒ wrong_person. «של דנה» שמתאר את **המסמך** ≠ «המספר של דנה».
הצעה: «של <שם>» ⇒ wrong_person רק כשהוא צמוד ל«מספר/טלפון», לא כשמסמך (חשבונית/קבלה/הזמנה) ביניהם.

AAAAAAA 🟡 · `RX[Intent.WRONG_PERSON]`: «החשבונית של דנה לא שלי, אני אחותה» ⇒ `unknown` — בעלת הקו מצהירה שהיא לא
הלקוחה, אבל אין השהיה ולא הסרה: התזכורות עם השם והסכום ממשיכות לאחות. הצעה: «אני (אח|אחות|בן|בת|אמא|אבא|…)ה?
(שלה|שלו)?» + «לא שלי» ⇒ wrong_person (בלי חשיפת החוב).
"""
from __future__ import annotations

import json
import re
from dataclasses import replace
from datetime import timedelta

import pytest

from app.channels import sent_mark, sent_since
from app.morning import _summary
from tests.conftest import gi_doc


def _trial(svc):
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat())


def _send(svc, text):
    _trial(svc)
    svc.sync()
    svc.inbound("sms", "050-1234567", text)
    r = svc.db.one("SELECT phone, opted_out, disputed FROM customers WHERE id=1")
    bodies = " ".join(d["body"] or "" for d in svc.db.q("SELECT body FROM drafts"))
    return r, bodies


@pytest.mark.parametrize("text", ["החשבונית לא שלי, אני דנה אבל לא הזמנתי", "אני דנה, זה לא המספר של החשבונית שלי"])
def test_649_customer_dispute_control(svc, fake_gi, text):
    r, _ = _send(svc, text)
    assert r["phone"] and r["disputed"] and not r["opted_out"]


def test_649_daughter_no_debt_disclosed_control(svc, fake_gi):
    r, bodies = _send(svc, "אני לא דנה, אני הבת שלה — מה החוב?")
    assert r["opted_out"] and not re.search(r"1,?200|₪", bodies)


@pytest.mark.parametrize("text,act", [("הסר", "reject"), ("הסר", "approve"), ("אני במצוקה", "reject")])
def test_648_closed_drafts_not_counted_control(svc, fake_gi, text, act):
    _send(svc, text)
    d = svc.db.one("SELECT id FROM drafts ORDER BY id DESC LIMIT 1")["id"]
    getattr(svc.inbox, f"{act}_draft")(d)
    s = _summary(svc)
    assert s["replies_to_approve"] == 0 and s["urgent"] == svc._open_urgent_count() == 0


@pytest.mark.parametrize("text", ["הסר", "אני במצוקה", "אני בן 15"])
def test_648_open_counted_without_pii_control(svc, fake_gi, text):
    _send(svc, text)
    s = _summary(svc)
    assert s["replies_to_approve"] >= 1 and s["urgent"] == svc._open_urgent_count() >= 1
    assert not re.search(r"דנה|כהן|05\d|1,?200", json.dumps(s, ensure_ascii=False))


def test_double_approve_sends_once_control(svc, fake_gi):
    _send(svc, "איך משלמים?")
    d = svc.db.one("SELECT id FROM drafts ORDER BY id DESC LIMIT 1")["id"]
    mark = sent_mark(svc.sender.sent)
    svc.inbox.approve_draft(d)
    with pytest.raises(Exception):  # noqa: B017 — כל סירוב מתאים: «כבר אושרה»
        svc.inbox.approve_draft(d)
    assert len([m for m in sent_since(svc.sender.sent, mark) if m["channel"] == "sms"]) == 1


@pytest.mark.parametrize("body", [None, "שלום דנה, נשמח לעזור, נחזור אלייך"])
def test_stale_balance_blocks_approve_control(svc, fake_gi, clock, body):
    _send(svc, "איך משלמים?")
    d = svc.db.one("SELECT id FROM drafts ORDER BY id DESC LIMIT 1")["id"]
    fake_gi.docs[0] = gi_doc(1, amount="500.00")
    clock.now += timedelta(minutes=5)
    svc.sync()
    mark = sent_mark(svc.sender.sent)
    svc.inbox.approve_draft(d, body=body)
    assert svc.db.one("SELECT decided_by FROM drafts WHERE id=?", (d,))["decided_by"] == "system:amount_changed"
    assert sent_since(svc.sender.sent, mark) == []


@pytest.mark.xfail(strict=True, reason="ZZZZZZ 🟠 «של דנה» שמתאר מסמך ⇒ wrong_person")
@pytest.mark.parametrize("text", ["זה לא המספר של החשבונית של דנה", "isn't her number on the invoice wrong?"])
def test_document_of_customer_not_wrong_person(svc, fake_gi, text):
    r, _ = _send(svc, text)
    assert r["phone"] and not r["opted_out"]


@pytest.mark.xfail(strict=True, reason="AAAAAAA 🟡 «החשבונית של דנה לא שלי, אני אחותה» ⇒ unknown")
def test_sister_not_customer_stops(svc, fake_gi):
    r, bodies = _send(svc, "החשבונית של דנה לא שלי, אני אחותה")
    assert r["opted_out"] and not re.search(r"1,?200|₪", bodies)
