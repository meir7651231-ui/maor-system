"""מנהל 645 · תיקון RRRRRR 🟠 (מבקר 417).

«זה הטלפון של הסבתא, היא נפטרה» זוהה wrong_person (תוספות 642/643) ⇒ phone=NULL + opted_out, בלי
paused_reason='deceased' (ר-6 — עזבון), וטיוטת «סליחה על ההטרדה!» נשלחה למשפחה אבלה. עכשיו פטירת בעל/ת הקו
גוברת על מספר-שגוי (כמו קטין), בעברית ובאנגלית. מספר-שגוי רגיל וקרוב-משפחה בוגר בחיים — ללא שינוי.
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


DECEASED = ["זה הטלפון של הסבתא, היא נפטרה",
            "זה הטלפון של אבא שלי, הוא נפטר בשבוע שעבר",
            "המספר הזה של אמא שלי, היא נפטרה",
            "this is my mom's phone, she passed away",
            "it's my dad's number, he died last month"]


@pytest.mark.parametrize("text", DECEASED)
def test_deceased_beats_wrong_person(text):
    got = _intents(text)
    assert "wrong_person" not in got and "cant_pay" in got


@pytest.mark.parametrize("text", ["זה הטלפון של אמא שלי", "wrong number", "זה הטלפון של אמא, היא בת 70",
                                  "she passed the exam, wrong number",
                                  "she died laughing, wrong number", "היא נפטרה? לא, היא בחיים, זה מספר שגוי",
                                  "he passed away? no, he's alive, wrong number"])
def test_wrong_person_unchanged(text):
    assert "wrong_person" in _intents(text)


@pytest.mark.parametrize("text", DECEASED[:2] + DECEASED[3:4])
def test_deceased_end_to_end(svc, fake_gi, text):
    _trial(svc)
    svc.sync()
    svc.inbound("sms", "050-1234567", text)
    row = svc.db.one("SELECT paused_reason, phone FROM customers WHERE id=1")
    assert row["paused_reason"] == "deceased"
    assert row["phone"]  # הטלפון לא נמחק — זו המשפחה, לא זר
    bodies = " ".join(r["body"] or "" for r in svc.db.q("SELECT body FROM drafts"))
    assert "ההטרדה" not in bodies
