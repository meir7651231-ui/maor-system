"""מנהל 584 · סגירת TTTT (מבקר 376): מפרידי Unicode בטלפון זר.

באג: `_PHONE_GROUPS_RX` הכיר רק רווח/מקף-ASCII/נקודה ⇒ «054–7777777» (אייפון/וורד ממירים מקף ל-en-dash),
«054_7777777», «054/7777777», מקף לא-שביר — לא זוהו כטלפון ⇒ שם+טלפון של צד שלישי נמסרו בעיון של הלקוחה.
שמירה: תאריכים/שברים/אסמכתאות עם לוכסן לא הופכים לטלפון; הטלפון של הלקוחה עצמה לא «זר».
"""
import pytest

from app.service import CollectService as C


@pytest.mark.parametrize("sep", ["‐", "‑", "‒", "–", "—", "―", "−",
                                 "_", "/", " ", " ", " – "])
def test_unicode_separator_phone_is_foreign(sep):
    assert C._has_foreign_contact(f"תתקשרו לרונית 054{sep}7777777", set())


@pytest.mark.parametrize("body", ["שילמתי ב-02/12/2026", "תשלום 1/3 בסך 500", "אסמכתא 123456789/01",
                                  "חשבונית 12345/2026", "סכום 1 500 ש״ח", "15–03–2026"])
def test_dates_amounts_refs_with_new_separators_are_not_phones(body):
    assert C._phone_candidates(body) == set()


def test_customers_own_phone_with_en_dash_not_foreign():
    own = C._phone_candidates("054-1234567")
    assert own and not C._has_foreign_contact("זה המספר שלי 054–1234567", own)
