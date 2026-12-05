"""מנהל 647 · מבקר 416/417 — PPPPPP 🟠 / QQQQQQ 🟡.

PPPPPP: «זה לא המספר של החשבונית» / «המספר הזה לא שייך לחשבונית/להזמנה» = ערעור על **מספר המסמך** של לקוחה
אמיתית ⇒ היה wrong_person (טלפון נמחק, הסרה, «סליחה על ההטרדה!»). עכשיו מחלוקת: החוב והטלפון נשמרים, דחוף לבעל
העסק. אם נשאר באותה הודעה אות מספר-שגוי אחר («…ואני לא מכירה אתכם») — מספר שגוי נשאר.
QQQQQQ: «isn't her number anymore» בלי «this» בתחילת הודעה ⇒ wrong_person (היה unknown).
"""
from __future__ import annotations

from dataclasses import replace
from datetime import timedelta

import pytest

from app.conversation import detect


def _intents(t):
    return [i.value for i in detect(t)]


def _trial(svc):
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat())


DOC = ["זה לא המספר של החשבונית", "המספר הזה לא שייך לחשבונית", "המספר לא שייך להזמנה", "זה לא המספר של הקבלה"]
# לא היו wrong_person גם לפני (unknown) — רק שלא יהפכו למספר שגוי
DOC_SOFT = ["המספר הזה אינו של החשבונית", "זה לא מספר העסקה שלי", "לא המספר של התשלום"]


@pytest.mark.parametrize("text", DOC)
def test_document_number_is_dispute_not_wrong_person(text):
    got = _intents(text)
    assert "wrong_person" not in got
    assert "dispute" in got


@pytest.mark.parametrize("text", DOC_SOFT)
def test_document_number_soft_not_wrong_person(text):
    assert "wrong_person" not in _intents(text)


@pytest.mark.parametrize("text", [
    "זה לא המספר שלו", "המספר הזה לא שייך לדנה", "זה לא הטלפון שלה",
    "זה לא המספר של החשבונית, ואני לא מכירה אתכם בכלל",
    "זה לא המספר שלה, וגם לא המספר של החשבונית",
    "wrong number", "זה לא המספר של הלקוח", "זה לא המספר של הלקוח שלכם, טעות"])
def test_phone_wrong_person_kept(text):
    assert "wrong_person" in _intents(text)


@pytest.mark.parametrize("text", ["isn't her number anymore, she moved", "isnt his number", "Sorry, isn't their phone",
                                  "is not her number"])
def test_isnt_her_number_without_this(text):
    assert "wrong_person" in _intents(text)


@pytest.mark.parametrize("text", ["the problem isn't her number, it's the amount", "what is her number?",
                                  "her number is 0501234567"])
def test_isnt_her_number_no_overreach(text):
    assert "wrong_person" not in _intents(text)


def test_invoice_number_keeps_phone_and_goes_to_owner(svc, fake_gi):
    _trial(svc)
    svc.sync()
    svc.inbound("sms", "050-1234567", "המספר הזה לא שייך לחשבונית")
    r = svc.db.one("SELECT phone, opted_out FROM customers WHERE id=1")
    assert r["phone"] and not r["opted_out"]
    drafts = " ".join(d["body"] for d in svc.db.q("SELECT body FROM drafts"))
    assert "ההטרדה" not in drafts
