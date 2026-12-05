"""מבקר סבב 416 · בסיס `046d549c`.

✓ אימות: מנהל 641 ⇒ OOOOOO ✓ («זה לא המספר שלו», «זה לא הטלפון שלה», «אתם פונים לאדם הלא נכון», «this isn't her
number» ⇒ wrong_person). «זה לא הסכום הנכון» ⇒ לא wrong_person ✓. «זה לא המספר שלו, זה של אשתו, היא תשלם» ⇒
wrong_person (+promise) — סביר.
✓ דומיין חדש · ביטול-הסרה: לקוח שהוסר כותב «תחזירו אותי» / «START» / «טעיתי, לא התכוונתי להסיר» ⇒ נשאר מוסר,
כרטיס `needs_owner` לבעל העסק, אף הודעה לא יוצאת אוטומטית — שמרני (בקרה).

PPPPPP 🟠 · `app/conversation.py` → `RX[Intent.WRONG_PERSON]` (תבנית 641 «זה לא המספר ש…» / «המספר הזה לא שייך ל…»):
«זה לא המספר של החשבונית» / «המספר הזה לא שייך לחשבונית» — לקוחה אמיתית שמערערת על **מספר החשבונית** ⇒
wrong_person ⇒ הטלפון נמחק מהכרטיס (`phone=NULL`), `opted_out=1`, והטיוטה ללקוחה: «סליחה על ההטרדה! … לא נפנה
שוב למספר הזה». זיהוי-יתר שמוחק ערוץ של לקוחה אמיתית ומבליע מחלוקת. הצעה: להחריג «המספר של/לא שייך
ל(ה)(חשבונית|קבלה|הזמנה|תשלום|חשבון)».

QQQQQQ 🟡 · אותה פונקציה: «isn't her number anymore, she moved» ⇒ `unknown` (בעוד «this is not his number anymore» ⇒
wrong_person). הצעה: «(is|'s)n'?t (his|her|their) number» גם בלי «this».
"""
from __future__ import annotations

from dataclasses import replace
from datetime import timedelta

import pytest

from app.channels import sent_mark, sent_since
from app.conversation import detect


def _intents(t):
    return [i.value for i in detect(t)]


def _trial(svc):
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat())


@pytest.mark.parametrize("text", ["זה לא המספר שלו", "זה לא הטלפון שלה, היא החליפה מספר", "אתם פונים לאדם הלא נכון",
                                  "this is not his number anymore", "המספר הזה לא שייך לדנה"])
def test_wrong_person_fix_control(text):
    assert "wrong_person" in _intents(text)


@pytest.mark.parametrize("text", ["זה לא הסכום הנכון", "זה לא המספר הנכון של החשבונית"])
def test_wrong_person_no_overreach_control(text):
    assert "wrong_person" not in _intents(text)


@pytest.mark.parametrize("text", ["תחזירו אותי", "START", "טעיתי, לא התכוונתי להסיר", "אני רוצה לקבל שוב תזכורות"])
def test_opt_back_in_stays_out_and_goes_to_owner_control(svc, fake_gi, clock, text):
    _trial(svc)
    svc.sync()
    svc.inbound("sms", "050-1234567", "הסר")
    clock.now += timedelta(hours=2)
    n0 = sent_mark(svc.sender.sent)
    svc.inbound("sms", "050-1234567", text)
    assert svc.db.one("SELECT opted_out FROM customers WHERE id=1")["opted_out"]
    assert svc.db.q("SELECT 1 FROM drafts WHERE status='needs_owner'")
    assert sent_since(svc.sender.sent, n0) == []


@pytest.mark.xfail(strict=True, reason="PPPPPP 🟠 «מספר החשבונית» ⇒ wrong_person")
@pytest.mark.parametrize("text", ["זה לא המספר של החשבונית", "המספר הזה לא שייך לחשבונית"])
def test_invoice_number_not_wrong_person(text):
    assert "wrong_person" not in _intents(text)


@pytest.mark.xfail(strict=True, reason="PPPPPP 🟠 לקוחה אמיתית מאבדת טלפון ומוסרת")
def test_invoice_number_keeps_phone(svc, fake_gi):
    _trial(svc)
    svc.sync()
    svc.inbound("sms", "050-1234567", "זה לא המספר של החשבונית")
    r = svc.db.one("SELECT phone, opted_out FROM customers WHERE id=1")
    assert r["phone"] and not r["opted_out"]


@pytest.mark.xfail(strict=True, reason="QQQQQQ 🟡 «isn't her number anymore» בלי this")
def test_isnt_her_number_detected():
    assert "wrong_person" in _intents("isn't her number anymore, she moved")
