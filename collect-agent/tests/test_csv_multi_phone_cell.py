"""גבי בדיקות 20.12 (→ חיבורים, דוח §3): תא טלפון עם שני מספרים («03-5555555 / 050-1234567») ⇒ השורה נדחתה
(«טלפון לא מזוהה ואין מייל תקין») אף שיש בו נייד תקין — הלקוח נעלם מהרשימה ולא נספר גם ב«בלי פרטי קשר» של
`contact_coverage`. עכשיו: פיצול לפי / , ; | ⇒ הנייד התקין הראשון; בלי נייד ⇒ המספר התקין הראשון (קווי ⇒ מייל)."""
from __future__ import annotations

from datetime import date

import pytest

from app import csv_import

TODAY = date(2026, 11, 20)
HEAD = "מספר חשבונית,שם לקוח,טלפון,מייל,יתרה לתשלום\n"


def _one(phone, email=""):
    res = csv_import.parse(HEAD + f'1,דנה,"{phone}",{email},100\n', today=TODAY)
    return res


@pytest.mark.parametrize("cell,want", [
    ("03-5555555 / 050-1234567", "050-1234567"),     # הדוח: קווי ואז נייד ⇒ הנייד
    ("050-1234567 / 03-5555555", "050-1234567"),
    ("03-5555555, 052-7654321", "052-7654321"),
    ("03-5555555; 0527654321", "0527654321"),
    ("050-1111111 | 052-2222222", "050-1111111"),     # שני ניידים ⇒ הראשון
    ("לא זמין / 054-3333333", "054-3333333"),         # חלק פסול נדלג
    ("527654321 / 35555555", "0527654321"),           # Excel מחק אפסים — מתוקן גם בפיצול
])
def test_split_picks_first_valid_mobile(cell, want):
    res = _one(cell)
    assert res.errors == [] and res.invoices[0].client_phone == want, (res.errors, res.invoices)


def test_landlines_only_keeps_first_valid_with_email():
    res = _one("03-5555555 / 04-6666666", "a@example.com")
    assert res.errors == [] and res.invoices[0].client_phone == "03-5555555"


@pytest.mark.parametrize("cell", ["050/1234567", "050-123,4567"])
def test_separator_inside_one_number_keeps_cell(cell):
    """הקו/פסיק בתוך מספר אחד ⇒ אף חלק לא תקין לבדו ⇒ התא כולו (כמו לפני התיקון) ⇒ נקלט."""
    res = _one(cell)
    assert res.errors == [] and res.invoices[0].client_phone == cell


def test_nothing_valid_still_rejected():
    res = _one("abc / 123")
    assert res.errors and "טלפון לא מזוהה" in res.errors[0]["error"]


@pytest.mark.parametrize("cell", ["050-1234567", "+972 50 123 4567", "972501234567", "501234567"])
def test_single_number_unchanged(cell):
    res = _one(cell)
    assert res.errors == [] and res.invoices[0].client_phone == csv_import._csv_phone_one(cell)


def test_coverage_counts_the_row(svc):
    r = svc.import_csv((HEAD + '1,דנה,"03-5555555 / 050-1234567",,100\n').encode())
    assert r["errors"] == [] and r["contacts"]["sms"] == 1, r
