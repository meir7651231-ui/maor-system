"""מנהל 728 (מבקר 476 · LLLLLLLLL) — מועד תשלום רחוק בעתיד ב-CSV בלי תאריך מסמך.

הבאג: «01/12/2062» (היפוך של 2026) נקלט בשקט כשאין עמודת תאריך מסמך ⇒ החשבונית «עוד לא הגיע מועדה»
ל-36 שנה ⇒ אף תזכורת, ובעל העסק בטוח שהיא בגבייה. התיקון: מועד מעל שנתיים מהיום ⇒ שגיאת שורה גלויה;
שאר הקובץ נקלט כרגיל.
"""
from datetime import date

import pytest

from app.csv_import import parse

TODAY = date(2026, 12, 9)
HEAD = "שם לקוח,טלפון,מספר חשבונית,סכום,תאריך לתשלום\n"


def _row(num: str, due: str) -> str:
    return f"דנה לוי,0501234567,{num},1200,{due}\n"


@pytest.mark.parametrize("due", ["01/12/2062", "01/12/2036", "2062-12-01", "10/12/2028", "01/01/99"])
def test_far_future_due_is_row_error(due):
    r = parse((HEAD + _row("1010", due)).encode(), today=TODAY)
    assert not r.invoices
    assert len(r.errors) == 1 and "רחוק בעתיד" in str(r.errors[0]) and "טעות בשנה" in str(r.errors[0])


@pytest.mark.parametrize("due", ["01/12/2026", "09/12/2026", "01/01/2027", "08/12/2028", "01/06/2025", "2027-06-30"])
def test_reasonable_due_still_imported(due):
    r = parse((HEAD + _row("1010", due)).encode(), today=TODAY)
    assert not r.errors and len(r.invoices) == 1 and r.invoices[0].due is not None


def test_bad_row_does_not_block_rest_of_file():
    raw = HEAD + _row("1010", "01/12/2062") + _row("1011", "01/12/2026")
    r = parse(raw.encode(), today=TODAY)
    assert [i.number for i in r.invoices] == ["1011"] and len(r.errors) == 1


def test_far_future_due_with_issued_column_keeps_existing_message():
    # עם תאריך מסמך — ההודעה הקיימת (הפעלה 120) קודמת, ללא שינוי
    raw = "שם לקוח,טלפון,מספר חשבונית,סכום,תאריך,תאריך לתשלום\nדנה לוי,0501234567,1010,1200,01/12/2026,01/12/2062\n"
    r = parse(raw.encode(), today=TODAY)
    assert not r.invoices and "אחרי תאריך המסמך" in str(r.errors[0])
