"""QA 21.12 §1א (המשך c61a901a, הוראת Grok): תא CSV עם כמה טלפונים.
(1) אחד המספרים כבר רשום ללקוח/ה **באותו שם** («052… / 050…» אחרי שנקלט 050) ⇒ נבחר הנייד הראשון ⇒ לקוח כפול באותו
    שם, החשבונית עברה אליו ותזכורת חדשה למספר השני (שוחזר: שני לקוחות «דנה כהן»). עכשיו: המספר המוכר עדיף.
(2) מפרידים שלא כוסו (השורה נדחתה): «050… או 052…», «03… - 050…» (מקף עם רווחים), «טל: 03… נייד: 050…».
גבולות: «050-1234567» / «050 - 1234567» = מספר אחד; לקוח בשם **אחר** על המספר הישן ⇒ לא נבחר (טלפון משותף).
"""
from __future__ import annotations

from dataclasses import replace
from datetime import date

import pytest

from app import csv_import

H = "מספר מסמך,שם לקוח,טלפון,מייל,סכום,סטטוס,תאריך,תאריך לתשלום\n"


def _row(num, name, phone):
    return f'{num},{name},"{phone}",,500,פתוח,01/10/26,15/10/26\n'


def _imp(svc, *rows):
    svc.s = replace(svc.s, source_system="csv")
    return svc.import_csv((H + "".join(rows)).encode())


def _custs(svc):
    return [(r["name"], r["phone"]) for r in svc.db.q("SELECT name, phone FROM customers ORDER BY id")]


@pytest.mark.parametrize("cell", ["052-7654321 / 050-1234567", "052-7654321 או 050-1234567",
                                  "נייד: 052-7654321 נייד: 050-1234567"])
def test_known_number_preferred_no_duplicate(svc, cell):
    _imp(svc, _row(9001, "דנה כהן", "050-1234567"))
    _imp(svc, _row(9001, "דנה כהן", cell))
    assert _custs(svc) == [("דנה כהן", "050-1234567")]
    assert svc.db.one("SELECT COUNT(*) n FROM audit WHERE action='csv_phone_known_preferred'")["n"] == 1


def test_new_invoice_same_customer_reordered_cell(svc):
    _imp(svc, _row(9001, "דנה כהן", "050-1234567"))
    _imp(svc, _row(9002, "דנה כהן", "052-7654321 / 050-1234567"))
    assert _custs(svc) == [("דנה כהן", "050-1234567")]
    assert {r["customer_id"] for r in svc.db.q("SELECT customer_id FROM invoices")} == {1}


def test_other_name_on_old_number_not_preferred(svc):
    """טלפון משותף: 050 רשום ל«יוסי לוי» ⇒ «דנה כהן» עם «052 / 050» מקבלת את הנייד הראשון (052), כמו קודם."""
    _imp(svc, _row(9001, "יוסי לוי", "050-1234567"))
    _imp(svc, _row(9002, "דנה כהן", "052-7654321 / 050-1234567"))
    assert ("דנה כהן", "052-7654321") in _custs(svc)


def test_no_known_number_first_mobile_as_before(svc):
    _imp(svc, _row(9001, "דנה כהן", "052-7654321 / 050-1234567"))
    assert _custs(svc) == [("דנה כהן", "052-7654321")]


TODAY = date(2026, 11, 20)
HEAD = "מספר חשבונית,שם לקוח,טלפון,מייל,יתרה לתשלום\n"


@pytest.mark.parametrize("cell,want", [
    ("050-1234567 או 052-7654321", "050-1234567"),
    ("03-5555555 - 050-1234567", "050-1234567"),
    ("03-5555555 – 050-1234567", "050-1234567"),
    ("טל: 03-5555555 נייד: 050-1234567", "050-1234567"),
    ("Tel: 03-5555555, Mobile: 052-7654321", "052-7654321"),
    ("050-1234567", "050-1234567"),          # מספר אחד — בלי שינוי
    ("050 - 1234567", "050 - 1234567"),      # מקף עם רווחים בתוך מספר אחד ⇒ התא כולו (כמו קודם)
])
def test_new_separators(cell, want):
    res = csv_import.parse(HEAD + f'1,דנה,"{cell}",,100\n', today=TODAY)
    assert res.errors == [] and res.invoices[0].client_phone == want, (res.errors, res.invoices)
