"""מנהל 735 (מבקר 482 RRRRRRRRR): מספר מסמך שהוא דומיין חשוף בסיומת IANA לא מוצג לחייב.

`customer_doc_number` בדק רק את 11 הסיומות של `_URLISH` ⇒ «חשבונית pay.page ע"ס…» ב-SMS — קישור לחיץ זר לצד קישור
התשלום. המפתח ב-DB (`clean_doc_number`) לא משתנה, ובעל העסק עדיין רואה את המספר המקורי.
"""
import pytest

from app.security import clean_doc_number, customer_doc_number


@pytest.mark.parametrize("num", ["pay.page", "inv-7.club", "INV.live", "NOGA.SHOP", "1001.app", "a.b.studio",
                                 "INV 12 pay.page", "pay.page/1001"])
def test_iana_domain_in_doc_number_is_hidden_from_customer(num):
    assert customer_doc_number(num) == ""
    assert clean_doc_number(num) == " ".join(num.split())      # המפתח ב-DB ביט-זהה


@pytest.mark.parametrize("num", ["1001", "INV-2026/0012", "INV.2026", "2026.12.001", "A.12", "No.123", "12.5",
                                 "חש-1001", "INV_77", "1001-A", "REF.0045", "v1.2.3", "INV.2026.0007"])
def test_ordinary_doc_numbers_unchanged(num):
    assert customer_doc_number(num) == num


def test_excel_float_still_normalised():
    assert customer_doc_number("1234.0") == "1234"
