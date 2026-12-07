"""Grok 7.12 · QA סט #28 (q28-06 / q28-22) — הוריאנטים העבריים שנשארו אחרי מנהל 654:
(1) מעצים כפול בפסוקית בתוך הודעה מעורבת — «נורא נורא במצוקה, אשלם מחר» ⇒ היה promise בלבד (בלי השהיה/דחוף).
(2) נושא-שם-עצם + «לא המספר שלה» — «הטלפון הזה לא המספר שלה» ⇒ היה unknown (התזכורות עם שם+סכום ממשיכות לצד שלישי)."""
from __future__ import annotations

import pytest

from app.conversation import detect


def _iv(t):
    return [i.value for i in detect(t)]


@pytest.mark.parametrize("text", ["נורא נורא במצוקה, אשלם מחר", "ממש במצוקה, אשלם בחודש הבא",
                                  "מאוד מאוד במצוקה. תנו לי זמן", "אני ממש ממש במצוקה"])
def test_intensified_distress_in_mixed_message(text):
    assert "distress" in _iv(text)


@pytest.mark.parametrize("text", ["לא במצוקה, אשלם מחר", "במצוקה כלכלית, אשלם", "מי אמר שאני במצוקה? אשלם"])
def test_no_false_distress(text):
    assert "distress" not in _iv(text)


@pytest.mark.parametrize("text", ["הטלפון הזה לא המספר שלה", "המספר הזה כבר לא הטלפון שלו", "הנייד הזה לא המספר שלהם"])
def test_noun_subject_not_her_number(text):
    assert "wrong_person" in _iv(text)


@pytest.mark.parametrize("text", ["הטלפון הזה לא המספר שלה?", "המספר שלה לא נכון", "המספר בחשבונית לא נכון"])
def test_no_false_wrong_person(text):
    assert "wrong_person" not in _iv(text)
