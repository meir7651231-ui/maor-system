"""מנהל 642 · תקיפת 641 — הטלפון של בן/בת משפחה ומספר שהוחלף.

«זה הטלפון של אשתי», «המספר הזה של אמא שלי», «it's my wife's phone», «היא כבר לא משתמשת במספר הזה», «he changed his
number» היו unknown ⇒ בלי השהיה, והתזכורות (עם שם החייבת והסכום) המשיכו לצד שלישי. «זה הטלפון של אשתי, אני אעביר לה»
היה **promise בלבד** — הבטחה בשם החייבת מפי צד שלישי. עקבי עם «המספר הזה שייך לאבא שלי» (כבר מספר שגוי).
בקרות: קרוב/ה מחוץ לרשימה («של העבודה»), מילת תשלום באותו משפט («אשלם בשבילה»), בקשה לשלוח למספר אחר.
"""
from __future__ import annotations

from dataclasses import replace
from datetime import timedelta

import pytest

from app.conversation import detect


def _intents(t):
    return [i.value for i in detect(t)]


@pytest.mark.parametrize("text", [
    "זה הטלפון של אשתי", "זה הטלפון של אשתי לא שלי", "זה הנייד של הבן שלי", "זה הפלאפון של אמא שלי",
    "המספר הזה של אמא שלי", "זה הטלפון של בעלי, הוא לא פה", "שלום, זה המספר של סבתא שלי",
    "זה הטלפון של אשתי, אני אעביר לה",
    "זה המספר שייך לאחותי", "it's my wife's phone", "this is my husband's phone", "that's my mom's number",
    "this is my wife's phone, I'll tell her", "this phone belongs to my mom", "the number is my dad's",
    "she doesn't use this number anymore", "he no longer uses this phone", "היא כבר לא משתמשת במספר הזה",
    "הוא לא משתמש יותר בטלפון הזה", "he changed his number", "she switched her phone number",
])
def test_kin_phone_wrong_person(text):
    assert "wrong_person" in _intents(text)


@pytest.mark.parametrize("text", [
    "זה הטלפון של העבודה", "זה הטלפון של אשתי, אשלם בשבילה מחר", "this is my wife's phone, I will pay for her",
    "תשלחו למספר של אשתי", "אשלם מהטלפון של אשתי", "זה המספר שלי", "he uses this number", "is this my wife's bill?",
    "she changed her mind", "היא לא משתמשת בכרטיס", "הוא החליף עבודה", "my wife will pay tomorrow",
    "יש לי את המספר של אשתי", "המספר של בעלי 052-1111111",
    "it's my wife's number 0521111111",
])

def test_no_overreach_control(text):
    assert "wrong_person" not in _intents(text)


@pytest.mark.parametrize("text", ["זה הטלפון של אשתי, אני אעביר לה", "it's my wife's phone", "he changed his number"])
def test_kin_phone_pauses_and_no_promise(svc, fake_gi, text):
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat())
    svc.sync()
    res = svc.inbound("sms", "050-1234567", text)
    r = svc.db.one("SELECT opted_out, paused_reason FROM customers WHERE id=1")
    assert r["opted_out"] or r["paused_reason"]
    # הבטחה מפי צד שלישי לא נרשמת כהבטחת החייבת
    assert res.get("intent") != "promise", res


@pytest.mark.parametrize("text", ["זה הטלפון של הבן שלי, הוא בן 12", "it's my son's phone, he's 14"])
def test_minor_age_not_swallowed(text):
    """קטין/ה עם גיל — MINOR (עצירה קשיחה), לא דיכוי-כתובת של מספר שגוי."""
    got = _intents(text)
    assert "wrong_person" not in got
    assert "minor" in got, got
