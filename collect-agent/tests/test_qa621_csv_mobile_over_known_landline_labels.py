"""QA 21.12 (621c423a, המשך 71062639): ייבוא CSV עם כמה טלפונים בתא.
(1) המספר המוכר הוריד מנייד לקווי: לקוחה עם 03 בלבד, הקובץ «050… / 03…» ⇒ נשאר 03 ⇒ בלי SMS אף שנוסף נייד.
    עכשיו: מוכר-קווי לא גובר על נייד חדש (אותו מסלול של שינוי פרטי קשר בקובץ). מוכר-נייד עדיין עדיף.
(2) עדיין נדחו: תוויות בלי נקודתיים («נייד 050… בית 03…») ו-«or» באנגלית.
"""
from __future__ import annotations

import pytest

from app import csv_import
from tests.test_qa_csv_multiphone_prefer_known_and_separators import _custs, _imp, _row


def test_known_landline_does_not_beat_new_mobile(svc):
    _imp(svc, _row(9001, "דנה כהן", "03-5555555"))
    _imp(svc, _row(9001, "דנה כהן", "050-1234567 / 03-5555555"))
    inv = svc.db.one("SELECT c.phone FROM invoices i JOIN customers c ON c.id=i.customer_id WHERE i.number='9001'")
    assert inv["phone"] == "050-1234567"
    assert not svc.db.q("SELECT 1 FROM audit WHERE action='csv_phone_known_preferred'")


def test_known_mobile_still_preferred(svc):
    _imp(svc, _row(9001, "דנה כהן", "052-7654321"))
    _imp(svc, _row(9001, "דנה כהן", "050-1234567 / 052-7654321"))
    assert _custs(svc) == [("דנה כהן", "052-7654321")]


def test_landline_only_cell_known_landline_kept(svc):
    _imp(svc, _row(9001, "דנה כהן", "03-5555555"))
    _imp(svc, _row(9001, "דנה כהן", "04-6666666 / 03-5555555"))
    assert _custs(svc) == [("דנה כהן", "03-5555555")]


@pytest.mark.parametrize("cell", ["נייד 050-1234567 בית 03-5555555", "050-1234567 or 03-5555555",
                                  "03-5555555 OR 050-1234567", "Mobile 050-1234567 Home 03-5555555",
                                  "טל. 03-5555555 נייד 050-1234567"])
def test_unlabeled_and_english_or_accepted(svc, cell):
    assert csv_import._csv_phone(cell) == "050-1234567"
    r = _imp(svc, _row(9001, "דנה כהן", cell))
    assert not r.get("errors"), r
    assert _custs(svc) == [("דנה כהן", "050-1234567")]


@pytest.mark.parametrize("cell", ["050-1234567", "050 - 1234567", "נייד 050-1234567"])
def test_single_number_unchanged(cell):
    assert csv_import.csv_phone_options(cell) == []
