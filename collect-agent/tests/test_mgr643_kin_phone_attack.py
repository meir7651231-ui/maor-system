"""מנהל 643 · תקיפת 642 (תפקיד מבקר) — הטלפון של בן/בת משפחה.

עקיפה: «זה הטלפון של אמא» / «של הסבתא» (בלי «שלי» — כך מדברים), «סבתי», «הנכד שלי», «בן הזוג שלי», «הגרושה שלי»,
«it's my stepdad's phone», «my mother-in-law's phone», «my ex's phone» ⇒ היו unknown (בלי השהיה; התזכורות עם שם החייבת
והסכום המשיכו לצד שלישי).
זיהוי-יתר: «זה הטלפון של אשתי שאני משתמש בו» / «…, תכתבו לי כאן» ⇒ היו wrong_person — דיכוי הכתובת כשהכותב/ת דווקא
מבקש/ת לפנות אליו/ה כאן (ייתכן שזו החייבת עצמה) ⇒ עכשיו כרטיס רגיל.
"""
from __future__ import annotations

import pytest

from app.conversation import detect


def _intents(t):
    return [i.value for i in detect(t)]


@pytest.mark.parametrize("text", [
    "זה הטלפון של אמא", "זה הטלפון של אבא", "זה הטלפון של הסבתא", "המספר הזה של אמא", "זה הטלפון של סבתי",
    "זה הטלפון של אחיין שלי", "זה הטלפון של הנכד שלי", "זה הטלפון של נכדתי", "זה הטלפון של בן הזוג שלי",
    "זה הטלפון של בת הזוג שלי", "זה הטלפון של הגרושה שלי", "זה הטלפון של הגרוש שלי",
    "it's my stepdad's phone", "it's my stepmom's phone", "this is my mother-in-law's phone",
    "this is my grandson's phone", "it's my fiancé's phone", "this is my ex's phone", "this phone belongs to my niece",
])
def test_kin_extended_wrong_person(text):
    assert "wrong_person" in _intents(text)


@pytest.mark.parametrize("text", [
    "זה הטלפון של אשתי שאני משתמש בו", "זה הטלפון של אשתי, תכתבו לי כאן", "זה הטלפון של בעלי, תשלחו לי לכאן",
    "my wife's phone, text me here", "this is my wife's phone, I'm using it now, text me here",
    "זה הטלפון של אבא שלך", "זה הטלפון של אמא של דנה", "is this my ex?", "my ex will pay",
    "אמא שלי תשלם", "זה הטלפון של אמא, אשלם מחר",
])
def test_no_overdetection(text):
    assert "wrong_person" not in _intents(text)


def test_642_regressions_kept():
    assert "wrong_person" in _intents("זה הטלפון של אשתי, אני אעביר לה")
    assert "wrong_person" in _intents("it's my wife's phone")
    assert "wrong_person" not in _intents("המספר של בעלי 052-1111111")


@pytest.mark.parametrize("text", [
    "אני בן 13 זה הטלפון של אמא", "אני בן 13 זה הטלפון של אמא שלי", "I'm 12, this is my mom's phone",
    "אני בת 14, זה הטלפון של אבא",
])
def test_minor_before_kin_stays_minor(text):
    """נתפס בריצה המלאה (test_ai_decisions::test_minor_stops_without_reply): גיל **לפני** «של אמא» ⇒ minor בלבד
    (wrong_person היה גובר על סיבת ההשהיה ⇒ דיכוי-כתובת במקום עצירה קשיחה של קטין/ה)."""
    got = _intents(text)
    assert "minor" in got and "wrong_person" not in got
