"""מנהל 531 · מבקר 338 RR: נקודה כמפריד אלפים בתא הסכום של CSV («1.200» ⇒ היה 1.20 ₪ בשקט).

הכלל: צורה דו-משמעית (קבוצת-אלפים 1–3 ספרות + נקודה יחידה + בדיוק 3 ספרות) ⇒ שגיאה גלויה בשורה, לא ניחוש.
כל שאר הצורות — ביט-זהה לקודם.
"""
from __future__ import annotations

import pytest

from app.csv_import import _amount_cell, parse

CSV_HEAD = "מספר מסמך,שם לקוח,טלפון,יתרה לתשלום,תאריך לתשלום\n"


@pytest.mark.parametrize("cell", ["1.200", "12.500", "350.000", "₪1.200", "1.200 ₪", "-1.200", "(1.200)", '1.200 ש"ח'])
def test_dot_thousands_rejected(cell):
    with pytest.raises(ValueError, match="לא חד-משמעי"):
        _amount_cell(cell)


@pytest.mark.parametrize(("cell", "agorot"), [
    ("1200.50", 120050), ("1,200", 120000), ("1,200.50", 120050), ("850", 85000), ("1.5", 150),
    ("12.50", 1250), ("1234.567", 123457), ("0.004", 0), ("₪ 99.90", 9990), ("500.-", 50000),
])
def test_unchanged_shapes(cell, agorot):
    assert _amount_cell(cell)[0] == agorot


def test_row_error_visible_others_imported():
    body = "5001,לקוח א,050-1234501,1.200,01/10/2026\n5002,לקוח ב,050-1234502,850,01/10/2026\n"
    r = parse((CSV_HEAD + body).encode())
    assert {i.number: i.amount_agorot for i in r.invoices} == {"5002": 85000}
    assert len(r.errors) == 1 and r.errors[0]["row"] == 2 and "לא חד-משמעי" in r.errors[0]["error"]


# ── מבקר 338 · OO (אותה הפעלה): צורת הסמיכות «אלפי» ──
def _paid(text):
    from app.conversation import respond
    from evals.harness import build_ctx
    return respond(text, build_ctx({})).paid_agorot


@pytest.mark.parametrize(("text", "agorot"), [
    ("שילמתי 2 אלפי שקלים", 200000), ("שילמתי 3 אלפי ש\"ח", 300000), ("העברתי 1.5 אלפי שקל", 150000),
    ("שילמתי 2 אלף", 200000), ("שילמתי 3 אלפים", 300000), ("שילמתי 750", 75000),
])
def test_construct_thousands(text, agorot):
    assert _paid(text) == agorot


def test_alfei_not_matched_inside_word():
    # «אלפיים» = 2000 כמילה — לא «אלפי»+«ים»; «2 אלפיות» לא אלפים
    assert _paid("שילמתי 2 אלפיות") != 200000
