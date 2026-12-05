"""מנהל 649 · מבקר 420 — XXXXXX 🟠 / YYYYYY 🟡.

XXXXXX: «זה לא המספר של חשבונית שלי, אני לא דנה» / «המספר הזה לא שייך לחשבון של דנה» ⇒ היה dispute (תבנית 647):
הטלפון נשמר והזר המשיך לקבל תזכורות, והלקוחה סומנה במחלוקת שלא העלתה. אות-שם מפורש גובר על «מספר-מסמך ⇒ מחלוקת».
YYYYYY: «she's not here, isn't her number» ⇒ היה unknown — הביטוי זוהה רק בתחילת הודעה.
"""
from __future__ import annotations

from datetime import date

import pytest

from app.conversation import Context, detect


def _i(text, name="דנה כהן"):
    return [i.value for i in detect(text, Context(today=date(2026, 12, 5), business="עסק בדוי", customer_name=name))]


@pytest.mark.parametrize("text", ["זה לא המספר של חשבונית שלי, אני לא דנה",
                                  "המספר הזה לא שייך לחשבון של דנה",
                                  "זה לא מספר החשבונית, ואני לא מכיר שום דנה"])
def test_named_stranger_beats_document_dispute(text):
    got = _i(text)
    assert "wrong_person" in got and "dispute" not in got


@pytest.mark.parametrize("text", ["זה לא המספר של החשבונית", "המספר הזה לא שייך לחשבונית שלי",
                                  "זה לא המספר של החשבונית, דנה כאן"])
def test_document_dispute_kept(text):
    got = _i(text)
    assert "dispute" in got and "wrong_person" not in got


@pytest.mark.parametrize("text", ["she's not here, isn't her number", "sorry. isn't her number",
                                  "she moved and isn't her number anymore"])
def test_isnt_her_number_mid_sentence(text):
    assert "wrong_person" in _i(text)


@pytest.mark.parametrize("text", ["call her, isn't her number on file?", "wait, isn't her number 0501234567?"])
def test_isnt_her_number_question_not_wrong_person(text):
    assert "wrong_person" not in _i(text)
