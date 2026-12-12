"""מנהל 786 — סגירת TTTTTTTTTT (מבקר 522): קובץ בלי שורת שמות עמודות.

עד היום: «העמודות שנמצאו בקובץ: «1001», «דנה כהן», «1200»» — שורת החשבונית הראשונה הוצגה כשמות עמודות.
עכשיו: שום שם עמודה לא זוהה בשורה הראשונה ויש בה תא דמוי-נתון ⇒ ההודעה אומרת שאין שורת שמות, בלי אף ערך ממנה.
"""
import pytest

from app.csv_import import NO_HEADER_ROW, _data_like, parse


def _err(text: str) -> str:
    with pytest.raises(ValueError) as e:
        parse(text.encode())
    return str(e.value)


@pytest.mark.parametrize("first", [
    "1001,דנה כהן,050-1234567,1200",
    "INV-1001,דנה כהן,1200 ש״ח",
    "דנה כהן,dana@example.com",
    "דנה כהן," + chr(0x200F) + "1.12.2026" + chr(0x200E) + ",₪1,200",
    "1001;דנה כהן;1200",
    "1001\tדנה כהן\t1200",
])
def test_headerless_first_row_is_not_echoed(first):
    m = _err(first + "\n" + first.replace("דנה כהן", "משה לוי") + "\n")
    assert m.startswith("חסרות עמודות חובה: «מספר חשבונית»") and m.endswith(NO_HEADER_ROW)
    assert "5 השורות הראשונות בקובץ. נראה שאין בקובץ שורת שמות עמודות" in m
    for leak in ("דנה", "כהן", "1001", "1200", "1,200", "dana", "050", "העמודות שנמצאו"):
        assert leak not in m, (leak, m)


def test_unrecognized_text_headers_are_still_listed():
    m = _err("מזהה,שם החברה,עמודה 1,טלפון 2\n1001,דנה כהן,5,6\n")
    assert m.endswith("העמודות שנמצאו בקובץ: «מזהה», «שם החברה», «עמודה 1», «טלפון 2»")
    assert "דנה" not in m and NO_HEADER_ROW not in m


def test_aging_report_with_a_recognized_column_is_a_header_row():
    """דוח גיול: «לקוח» מזוהה ⇒ השורה היא שורת שמות, גם אם «0-30» נראה כמו נתון."""
    m = _err("לקוח,0-30,31-60,90+\nדנה כהן,100,0,0\n")
    assert m.endswith("העמודות שנמצאו בקובץ: «לקוח», «0-30», «31-60», «90+»")
    assert "«שם לקוח» (או" not in m and NO_HEADER_ROW not in m


def test_headerless_file_with_dates_and_today_is_still_headerless():
    from datetime import date
    with pytest.raises(ValueError) as e:
        parse("1001,דנה כהן,01/11/2026,1200\n1002,משה לוי,05/11/2026,300\n".encode(), today=date(2026, 12, 1))
    assert str(e.value).endswith(NO_HEADER_ROW) and "דנה" not in str(e.value)


def test_debit_credit_hint_and_valid_file_unaffected():
    assert "בקובץ יש עמודות חובה/זכות" in _err("מספר חשבונית,שם לקוח,חובה,זכות\n1001,דנה כהן,100,0\n")
    r = parse("מספר חשבונית,שם לקוח,טלפון,סכום\n1001,דנה כהן,0501234567,1180\n".encode())
    assert [(i.number, i.amount_agorot) for i in r.invoices] == [("1001", 118000)]


@pytest.mark.parametrize("cell,expected", [
    ("1001", True), ("1,200 ₪", True), ("INV-1001", True), ("a@b.co", True), ("0-30", True),
    ("עמודה 1", False), ("שם לקוח", False), ("Subtotal", False), ("", False), ("₪", False),
])
def test_data_like(cell, expected):
    assert _data_like(cell) is expected
