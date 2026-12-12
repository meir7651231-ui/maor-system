"""מנהל 788 · סגירת UUUUUUUUUU (מבקר 524): תא סטטוס «שולם» / «התקבל» בשורת נתונים אינו הופך אותה לשורת שמות.

לפני: `_columns` זיהה את התא כעמודת «שולם» ⇒ ההודעה הציגה את נתוני הלקוחה כ«עמודות שנמצאו».
עכשיו (`_header_cols`): שורה שהשם היחיד שזוהה בה הוא «שולם» ויש בה תא דמוי-נתון שאינו טווח גיול = נתונים.
"""
from __future__ import annotations

import pytest

from app.csv_import import NO_HEADER_AFTER_TITLE, NO_HEADER_ROW, parse


def _err(raw: str) -> str:
    with pytest.raises(ValueError) as ei:
        parse(raw.encode())
    return str(ei.value)


@pytest.mark.parametrize("status", ["שולם", "התקבל", "נתקבל", "Paid", "received", "שולם עד כה"])
def test_first_row_data_with_paid_status(status):
    msg = _err(f"1001,דנה כהן,050-1234567,1200,{status}\n1002,משה לוי,052-7654321,300,פתוח\n")
    assert NO_HEADER_ROW in msg
    assert "דנה כהן" not in msg and "העמודות שנמצאו" not in msg
    for name in ("«מספר חשבונית»", "«שם לקוח»", "«סכום»"):
        assert name in msg


def test_paid_status_only_in_second_row_is_not_shown_as_header():
    """השורה השנייה (עם «שולם») לא נבחרת כ«שורה הכי דומה לשורת שמות»."""
    msg = _err("1001,דנה כהן,050-1234567,1200,פתוח\n1002,משה לוי,052-7654321,300,שולם\n")
    assert NO_HEADER_ROW in msg
    assert "משה לוי" not in msg and "דנה כהן" not in msg


def test_title_row_then_data_with_paid_status():
    msg = _err("דוח חשבוניות\n1001,דנה כהן,050-1234567,1200,שולם\n1002,משה לוי,052-7654321,300,שולם\n")
    assert NO_HEADER_AFTER_TITLE in msg
    assert "דנה כהן" not in msg and "דוח חשבוניות" not in msg


def test_semicolon_file_with_paid_status():
    msg = _err("1001;דנה כהן;dana@example.com;1200;שולם\n")
    assert NO_HEADER_ROW in msg and "dana" not in msg


@pytest.mark.parametrize("header", ["שולם,0-30,31-60,90+", "שולם,הערה,עיר", "התקבל,0 - 30,61–90"])
def test_real_header_with_only_paid_recognized_is_still_shown(header):
    """שורת שמות אמיתית (טקסט / טווחי גיול) שבה זוהה רק «שולם» — מוצגת כמו קודם."""
    msg = _err(header + "\n100,200,300,400\n")
    assert "העמודות שנמצאו בקובץ" in msg and "«" + header.split(",")[0] + "»" in msg
    assert "נראה שאין בקובץ שורת שמות" not in msg


def test_aging_header_with_client_still_shown():
    msg = _err("לקוח,0-30,31-60,שולם\nדנה,100,200,50\n")
    assert "העמודות שנמצאו בקובץ: «לקוח», «0-30», «31-60», «שולם»" in msg
    assert "«שם לקוח»" not in msg.split("—")[0]


def test_valid_file_with_paid_column_and_status_values_unchanged():
    res = parse("מספר חשבונית,שם לקוח,טלפון,סכום,שולם\n1001,דנה כהן,050-1234567,1200,0\n".encode())
    assert len(res.invoices) == 1 and res.invoices[0].amount_agorot == 120000
