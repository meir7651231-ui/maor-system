"""מנהל 646 — סגירת מבקר 418: SSSSSS 🟠 · TTTTTT 🟡 · UUUUUU 🟡.

SSSSSS: לשונות-אבל על בעל/ת הקו (ז״ל · ע״ה · זכרונו לברכה · המנוח/ה · «כבר לא איתנו» ·
«לא בין החיים» · late · «passed … this is her phone») ⇒ deceased (ר-6), קודם ל-wrong_person/unknown.
TTTTTT: «זה הטלפון של אמא, היא במצוקה/מאושפזת» ⇒ השהיה רגישה (לא הסרה).
UUUUUU: «נפטרה מהחוב» ⇒ טענת תשלום, לא פטירה.
"""
from __future__ import annotations

from datetime import date

import pytest

from app.conversation import Context, Intent, detect, respond


def _decide(text):
    return respond(text, Context(today=date(2026, 12, 5), business="עסק בדוי", customer_name="דנה"))


@pytest.mark.parametrize("text", [
    "זה הטלפון של אבא ז״ל", "זה הטלפון של אבא ז\"ל", "זה הטלפון של סבתא ע״ה",
    "זה המספר של אמי זכרונה לברכה", "זה הטלפון של סבא, הוא כבר לא איתנו", "זה הטלפון של המנוח",
    "זה המספר של אמי המנוחה", "זה הטלפון של אבא, הוא לא בין החיים",
    "this is my late father's phone", "my grandma passed, this is her phone",
    "it's my mom's phone, she passed last month",
    "this was my dad's number, he's no longer with us",
])
def test_mourning_euphemism_is_deceased_not_wrong_person(text):
    found = detect(text)
    assert Intent.WRONG_PERSON not in found and Intent.UNKNOWN not in found and Intent.CANT_PAY in found
    d = _decide(text)
    assert "deceased" in d.tags and "sensitive" in d.tags and "ההטרדה" not in (d.reply or "")


@pytest.mark.parametrize("text", [
    "אחרי המנוחה אשלם",                         # «המנוחה» = ההפסקה
    "הוא לא איתנו כרגע, אחזור אליכם",          # בלי «כבר» — לא כאן כרגע
    "היא כבר לא איתנו בחברה",                   # עזיבה
    "הוא כבר לא איתנו, הוא עזב לפני חודש",     # עזיבה
    "she passed the exam, this is her phone",   # passed + מושא
    "זה הטלפון של אשתי, היא לא מכירה אתכם",    # מספר שגוי רגיל
])
def test_no_false_deceased(text):
    assert not _deceased(text)


def _deceased(text):
    from app.conversation import _deceased_holder, _fold, normalize
    return _deceased_holder(normalize(_fold(text)))


def test_wrong_person_control_kept():
    assert Intent.WRONG_PERSON in detect("זה הטלפון של אשתי, היא לא מכירה אתכם")


@pytest.mark.parametrize("text", ["זה הטלפון של אמא, היא במצוקה", "זה הטלפון של אמא, היא מאושפזת",
                                  "it's my mom's phone, she's in the hospital"])
def test_holder_unwell_pauses_not_removes(text):
    found = detect(text)
    assert Intent.WRONG_PERSON not in found and Intent.CANT_PAY in found
    d = _decide(text)
    assert "sensitive" in d.tags and "deceased" not in d.tags and "ההטרדה" not in (d.reply or "")


@pytest.mark.parametrize("text", ["זה הטלפון של אמא, היא נפטרה מהחוב הזה מזמן", "היא נפטרה מהחוב",
                                  "הוא נפטר מהחשבונית הזאת כבר"])
def test_rid_of_debt_is_paid_claim(text):
    assert not _deceased(text)
    found = detect(text)
    assert Intent.PAID_CLAIM in found and Intent.WRONG_PERSON not in found
    assert "מצטערים לשמוע" not in (_decide(text).reply or "")


def test_euphemism_with_payment_promise_still_flags_estate():
    """כמו «הוא נפטר לפני שנה, אני הבן ואני אשלם» (645) ⇒ deceased — בעל העסק מחליט מול העיזבון."""
    d = _decide("אמא שלי ע״ה, אני אשלם בשבילה")
    assert "deceased" in d.tags


@pytest.mark.parametrize("text", ["זה הטלפון של הסבתא, היא נפטרה", "אמא שלי נפטרה בשבוע שעבר"])
def test_real_death_still_deceased(text):
    assert _deceased(text)
