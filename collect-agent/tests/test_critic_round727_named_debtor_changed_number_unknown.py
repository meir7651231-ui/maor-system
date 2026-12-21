"""מבקר 727 (TTTTTTTTTTTTTTTTTT 🔴): שארית 642 — «<שם החייבת> החליפה מספר» ⇒ UNKNOWN.
642 סגר «היא כבר לא משתמשת במספר הזה», «he changed his number», «she doesn't use this number anymore». אבל עם שם
החייבת: «דנה כבר לא משתמשת במספר הזה», «דנה החליפה מספר», «Dana changed her number», «this number no longer belongs
to Dana» ⇒ UNKNOWN (בלי הסרה/השהיה) — התזכורות, עם שם החייבת והסכום, ממשיכות להגיע לבעל/ת המספר החדש/ה.
בקרות: «היא כבר לא משתמשת במספר הזה» / «he changed his number» (642) / «זה כבר לא המספר של דנה» /
«המספר הזה כבר לא של דנה» ⇒ wrong_person; «דנה תשלם מחר» ⇒ לא wrong_person.
"""
import pytest

from app.conversation import detect


def _intents(t):
    return [i.value for i in detect(t)]


@pytest.mark.xfail(strict=True, reason="TTTTTTTTTTTTTTTTTT: שם החייבת במקום כינוי ⇒ UNKNOWN")
@pytest.mark.parametrize("text", ["דנה כבר לא משתמשת במספר הזה", "דנה החליפה מספר", "Dana changed her number",
                                  "this number no longer belongs to Dana"])
def test_named_changed_number_wrong_person(text):
    assert "wrong_person" in _intents(text)


@pytest.mark.parametrize("text", ["היא כבר לא משתמשת במספר הזה", "he changed his number", "זה כבר לא המספר של דנה",
                                  "המספר הזה כבר לא של דנה"])
def test_control_wrong_person(text):
    assert "wrong_person" in _intents(text)


def test_control_named_promise_not_wrong_person():
    assert "wrong_person" not in _intents("דנה תשלם מחר")


@pytest.mark.xfail(strict=True, reason="TTTTTTTTTTTTTTTTTT")
def test_end_to_end_named_changed_number_pauses(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "Dana changed her number")
    r = svc.db.one("SELECT opted_out, paused_reason FROM customers WHERE id=1")
    assert r["opted_out"] or r["paused_reason"]


def test_control_end_to_end_pronoun_pauses(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "he changed his number")
    r = svc.db.one("SELECT opted_out, paused_reason FROM customers WHERE id=1")
    assert r["opted_out"] or r["paused_reason"]
