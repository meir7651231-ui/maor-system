"""מנהל 641 · מבקר 415 OOOOOO 🟠 — ניסוחי צד-שלישי של «מספר שגוי».

«זה לא המספר שלו», «זה לא הטלפון שלה», «המספר הזה לא שייך לדנה», «אתם פונים לאדם הלא נכון», «this isn't her number»
היו unknown ⇒ בלי השהיה, והתזכורות (עם שם החייבת והסכום) המשיכו להגיע לצד שלישי. בקרות: אזכור «המספר שלו» בלי
שלילה צמודה (בקשה לשלוח למספר אחר, «לא עונה למספר שלו») לא מזוהה כמספר שגוי.
"""
from __future__ import annotations

from dataclasses import replace
from datetime import timedelta

import pytest

from app.conversation import detect


def _intents(t):
    return [i.value for i in detect(t)]


@pytest.mark.parametrize("text", [
    "זה לא המספר שלו", "זה לא הטלפון שלה", "זאת לא הנייד שלה", "זה כבר לא המספר שלהם", "שלום, זה לא המספר שלו",
    "תודה, זה לא הטלפון שלה!", "לא המספר שלה", "המספר הזה לא שייך לדנה", "הטלפון לא שייך לו", "המספר הזה לא שלה",
    "אתם פונים לאדם הלא נכון", "פניתם לאדם הלא נכון", "שלחתם לבן אדם הלא נכון", "אתם כותבים למישהי לא נכונה",
    "this isn't her number", "this is not his phone", "that's not their number", "it aint her cell",
    "you're texting the wrong person", "ur messaging the wrong guy",
])
def test_third_party_wrong_person_detected(text):
    assert "wrong_person" in _intents(text)


@pytest.mark.parametrize("text", [
    "יש לי את המספר שלו", "הוא לא עונה למספר שלו", "תשלחו למספר שלו", "אני לא יודע את המספר שלו",
    "her number is 050-1111111", "the payment isn't her responsibility", "אשלם מחר",
    "פונים לאדם נכון, אשלם מחר",
])
def test_no_overreach_control(text):
    assert "wrong_person" not in _intents(text)


@pytest.mark.parametrize("text", ["זה לא הטלפון שלה", "אתם פונים לאדם הלא נכון", "this isn't her number"])
def test_third_party_pauses_reminders(svc, fake_gi, text):
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat())
    svc.sync()
    svc.inbound("sms", "050-1234567", text)
    r = svc.db.one("SELECT opted_out, paused_reason FROM customers WHERE id=1")
    assert r["opted_out"] or r["paused_reason"]
