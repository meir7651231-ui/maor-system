"""מנהל 689 (מבקר 444 · AAAAAAAA) — «I don't owe this» ⇒ מחלוקת.

הבאג: רק «I don't owe you / anything / nothing» זוהה. «I don't owe this / that / it / this money / the full amount»,
«we don't owe you anything», «I don't think I owe this» ⇒ UNKNOWN בלי השהיה — התזכורות המשיכו ללקוח שחולק על החוב,
וב«my address is wrong and I don't owe this» הכרטיס הציג רק ✏️ תיקון פרט («זו לא מחלוקת על החוב»).
"""
import pytest

from app.conversation import Intent, detect

DISPUTES = [
    "I don't owe this", "I do not owe this", "i dont owe this", "I don’t owe this", "I don't owe that",
    "i don't owe it", "I don't owe this money", "I don't owe this amount", "I don't owe the full amount",
    "I don't owe this much", "i do not owe any of this", "i don't owe you this", "i don't owe you a penny",
    "i don't owe a single cent", "i don't owe your late fees", "I don't owe that money", "i don't owe the invoice",
    "i don't owe this month's bill",
    "we don't owe this", "we don't owe you anything", "we do not owe anything", "we owe nothing", "we owe you nothing",
    "I don't think I owe this", "i do not believe i owe that", "we don't think we owe anything",
    "i don't agree that i owe this",
    "my address is wrong and I don't owe this", "hello, sorry but I don't owe this. please check",
]

NOT_DISPUTES = [
    "do i owe this?", "don't I owe this?", "why do i owe this?", "what do i owe?", "how much do i owe",
    "i know i owe this", "i think i owe this", "i owe this, will pay friday", "sorry i owe it, paying now",
    "you don't owe me this", "i don't own this", "i don't know what i owe", "I don't think so", "we owe you thanks",
    "i don't owe this week, right? next week", "i don't owe it to you to answer", "i don't owe this to anyone",
]


@pytest.mark.parametrize("text", DISPUTES)
def test_dont_owe_this_is_dispute(text):
    assert Intent.DISPUTE in detect(text), text


@pytest.mark.parametrize("text", NOT_DISPUTES)
def test_not_a_dispute(text):
    assert Intent.DISPUTE not in detect(text), text


@pytest.mark.parametrize("text", ["I don't owe this", "we don't owe you anything", "I don't think I owe this"])
def test_pauses_and_owner_sees_dispute(svc, text):
    svc.sync()
    svc.plan()
    res = svc.inbound("sms", "972501234567", text)
    assert res["intent"] == "dispute"
    assert res["stop"] == "pause"
    assert svc.db.q("SELECT disputed FROM customers WHERE disputed=1")


def test_address_fix_with_dont_owe_this_keeps_dispute(svc):
    """688 + 689: בקשת תיקון פרט לצד «I don't owe this» — המחלוקת לא מוסתרת מאחורי כרטיס ✏️, והבקשה עדיין נרשמת."""
    svc.sync()
    svc.plan()
    res = svc.inbound("sms", "972501234567", "my address is wrong and I don't owe this")
    assert res["intent"] == "dispute"
    assert res["stop"] == "pause"
    assert svc.db.q("SELECT 1 FROM dsr WHERE kind='correction'")


def test_question_does_not_pause(svc):
    svc.sync()
    svc.plan()
    res = svc.inbound("sms", "972501234567", "do i owe this?")
    assert res["intent"] != "dispute"
    assert not svc.db.q("SELECT 1 FROM customers WHERE disputed=1")
