"""מנהל 644 · תקיפת 643 (תפקיד מבקר) — הטלפון של בן/בת משפחה, סבב ב׳.

עקיפה 🟠: גיל **בוגר** באותה שורה — «זה הנייד של הבת שלי, היא בת 30» · «זה הטלפון של סבתא, היא בת 90» ⇒ היו unknown
(חסימת-הספרה של 642/643 חסמה **כל** ספרה, לא רק גיל קטין/מספר טלפון) ⇒ התזכורות עם שם החייבת והסכום המשיכו לצד שלישי.
זיהוי-יתר 🟡: «זה הטלפון של אמא? לא, שלי» (הכותב/ת מתקן/ת — הטלפון שלו/ה) · «זה הטלפון של אמא, תעבירו לי את הקישור» /
«שלחו לי את החשבונית» (מעורב/ת בתשלום) ⇒ היו wrong_person — דיכוי הכתובת של מי שאולי החייבת עצמה.
"""
from __future__ import annotations

import pytest

from app.conversation import detect


def _intents(t):
    return [i.value for i in detect(t)]


@pytest.mark.parametrize("text", [
    "זה הנייד של הבת שלי, היא בת 30", "זה הטלפון של סבתא, היא בת 90", "המספר הזה של אמא שלי, היא בת 65",
    "זה הטלפון של הבן שלי, הוא בן 18", "זה הטלפון של אבא, הוא בן 100",
])
def test_adult_age_still_wrong_person(text):
    got = _intents(text)
    assert "wrong_person" in got and "minor" not in got


@pytest.mark.parametrize("text", [
    "זה הטלפון של הבן שלי, הוא בן 12", "זה הטלפון של הבת שלי, היא בת 17", "אני בן 13 זה הטלפון של אמא",
    "זה הטלפון של אמא, אני בת 9",
])
def test_minor_age_still_minor_only(text):
    got = _intents(text)
    assert "minor" in got and "wrong_person" not in got


@pytest.mark.parametrize("text", [
    "זה הטלפון של אמא? לא, שלי", "זה הטלפון של אמא, לא, זה שלי", "זה הטלפון של אמא, תעבירו לי את הקישור",
    "זה הטלפון של אמא, שלחו לי את החשבונית", "זה הטלפון של אשתי, תשלחי לי קישור",
    "it's my mom's phone, send me the link",
])
def test_self_claim_or_link_request_not_wrong_person(text):
    assert "wrong_person" not in _intents(text)


@pytest.mark.parametrize("text", [
    "זה הטלפון של אמא, לא שלי", "זה הטלפון של אמא", "זה הטלפון של אשתי, אני אעביר לה", "it's my wife's phone",
])
def test_643_detections_kept(text):
    assert "wrong_person" in _intents(text)


def test_phone_number_still_blocks():
    """«המספר של בעלי 052-…» = מסירת מספר חלופי (642) — ספרות טלפון עדיין חוסמות את תבנית-הקרוב."""
    assert "wrong_person" not in _intents("המספר של בעלי 052-1111111")
    assert "wrong_person" not in _intents("המספר הזה של בעלי, תתקשרו אליו ל-052-1111111")
