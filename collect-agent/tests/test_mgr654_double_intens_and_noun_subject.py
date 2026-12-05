"""מנהל 654 · QA סט עיוור #28 — שני ה-🟠 לגבי מנוע.

q28-06: מעצים כפול — «אני ממש ממש / מאוד מאוד / נורא נורא במצוקה» ⇒ היה unknown (בלי השהיה ובלי התראה דחופה),
בעוד «אני ממש במצוקה» ⇒ distress. עכשיו עד 3 מעצימים מהרשימה הסגורה.
q28-22: נושא שם-עצם באנגלית — «this phone isn't her number», «this number isn't hers anymore» ⇒ היה unknown (זר
ממשיך לקבל תזכורות על חוב של אחרת). עכשיו wrong_person; שאלה ומספר-מסמך — לא.
"""
from __future__ import annotations

from datetime import date

import pytest

from app.conversation import Context, detect


def _i(text, name="דנה כהן"):
    return [i.value for i in detect(text, Context(today=date(2026, 12, 5), business="עסק בדוי", customer_name=name))]


@pytest.mark.parametrize("text", [
    "אני ממש ממש במצוקה", "אני מאוד מאוד במצוקה", "אני נורא נורא במצוקה", "אני ממש מאד במצוקה",
    "שלום, אני ממש ממש בדיכאון, תעזרו לי", "אני ממש ממש ממש במצוקה",
])
def test_double_intensifier_is_distress(text):
    assert "distress" in _i(text)


@pytest.mark.parametrize("text", ["אני ממש במצוקה", "אני ממש בדיכאון"])
def test_single_intensifier_still_distress(text):
    assert "distress" in _i(text)


@pytest.mark.parametrize("text", ["אני ממש ממש שמח", "מי אמר אני ממש ממש במצוקה?"])
def test_intensifier_alone_not_distress(text):
    assert "distress" not in _i(text)


@pytest.mark.parametrize("text", [
    "this phone isn't her number", "sorry but this phone isn't her number anymore",
    "this number isn't hers anymore", "this number isn't hers", "this number isn't his.",
    "the number isn't his, he moved", "this phone isn't my number",
])
def test_noun_subject_is_wrong_person(text):
    assert "wrong_person" in _i(text)


@pytest.mark.parametrize("text", [
    "this number isn't hers?", "is this number hers?", "this number isn't his invoice number",
    "the number isn't hers on the invoice",
])
def test_question_or_document_not_wrong_person(text):
    assert "wrong_person" not in _i(text)
