"""מנהל 651 · מבקר 421 — ZZZZZZ 🟠 / AAAAAAA 🟡.

ZZZZZZ: תוספת 649 («<מסמך> של <שם הלקוח>» ⇒ wrong_person) תפסה גם «זה לא המספר של החשבונית של דנה» — ערעור על מספר
המסמך ⇒ הטלפון נמחק והלקוחה מוסרת. עכשיו רק צורת «המספר (הזה) לא **שייך** ל<מסמך> של דנה». ובאנגלית «isn't her number
on the invoice wrong?» (שאלה / «on the invoice») ⇒ לא מספר שגוי.
AAAAAAA: «החשבונית של דנה לא שלי, אני אחותה» ⇒ היה unknown. שלילת בעלות + הצהרת קרבה ⇒ wrong_person.
"""
from __future__ import annotations

from datetime import date

import pytest

from app.conversation import Context, detect


def _i(text, name="דנה כהן"):
    return [i.value for i in detect(text, Context(today=date(2026, 12, 5), business="עסק בדוי", customer_name=name))]


@pytest.mark.parametrize("text", ["זה לא המספר של החשבונית של דנה", "זה לא המספר של ההזמנה של דנה"])
def test_document_of_customer_is_dispute(text):
    got = _i(text)
    assert "dispute" in got and "wrong_person" not in got


@pytest.mark.parametrize("text", ["isn't her number on the invoice wrong?", "isn't her number on the order?",
                                  "isn't her number 0501234567?"])
def test_en_question_not_wrong_person(text):
    assert "wrong_person" not in _i(text)


@pytest.mark.parametrize("text", ["המספר הזה לא שייך לחשבון של דנה", "isn't her number anymore, she moved",
                                  "sorry, isn't her number"])
def test_649_wrong_person_kept(text):
    assert "wrong_person" in _i(text)


@pytest.mark.parametrize("text", ["החשבונית של דנה לא שלי, אני אחותה", "החשבונית לא שלי, אני אחותה",
                                  "החוב לא שלי, אני הבעל שלה", "זה לא שלי, אני הבן שלה",
                                  "the invoice is not mine, i'm her sister"])
def test_kin_denial_is_wrong_person(text):
    got = _i(text)
    assert "wrong_person" in got and "dispute" not in got


@pytest.mark.parametrize("text", ["אני אחותה, היא תשלם מחר", "החשבונית לא שלי, אני דנה", "החשבונית לא שלי",
                                  "זה לא שלי, אני חברה בע\"מ"])
def test_no_kin_or_no_denial_unchanged(text):
    assert "wrong_person" not in _i(text)
