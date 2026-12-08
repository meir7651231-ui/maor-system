"""מנהל 701 · OOOOOOOO (מבקר 454): תא סכום עם מעריך ענק («1e400», «1E+999999999») לא מפיל את הייבוא.

הבאג: `parse_amount_agorot` קיבל את המחרוזת (Decimal תקין, סופי), ו-`quantize` זרק `decimal.InvalidOperation` —
ArithmeticError, לא ValueError. `csv_import.parse` מדלג על שורה רק ב-ValueError, ושני נתיבי ה-HTTP תופסים רק
ValueError / UnicodeDecodeError ⇒ **כל** הקובץ נפל ב-500 בלי הודעה ואף שורה לא נקלטה. אותו מפענח משמש את מסמכי ה-API.
התיקון במקור היחיד (`app/integrations/base.py`): חריגת Decimal בחשבון ⇒ ValueError «סכום לא סביר», שגיאת שורה.
"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app import csv_import
from app.integrations.base import parse_amount_agorot
from app.main import create_app
from tests.conftest import AUTH, OWNER_TOKEN, gi_doc

HDR = "מספר מסמך,שם לקוח,טלפון,יתרה לתשלום\n2001,דנה כהן,050-1234567,1200\n"
HUGE = ["1e400", "1E+999999999", "-1e400", "1e30", "+1E400", "1.5e400", "1e999999999999999999"]


@pytest.fixture
def api(svc):
    return TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH, raise_server_exceptions=False)


@pytest.mark.parametrize("amt", HUGE)
def test_huge_exponent_is_value_error_unreasonable(amt):
    with pytest.raises(ValueError, match="סכום לא סביר"):
        parse_amount_agorot(amt)


@pytest.mark.parametrize("amt", HUGE)
def test_huge_exponent_respects_small_cap_too(amt):
    with pytest.raises(ValueError, match="סכום לא סביר"):
        parse_amount_agorot(amt, max_agorot=100)


@pytest.mark.parametrize("amt,agorot", [
    ("1e2", 10_000), ("1E+3", 100_000), ("1e7", 1_000_000_000), ("1e8", 10_000_000_000),   # בדיוק התקרה ⇒ נקלט
    ("100000000", 10_000_000_000), ("99999999.99", 9_999_999_999), ("-1e8", -10_000_000_000),
    ("1200.5", 120_050), ("0.005", 1), ("0", 0),
])
def test_legit_amounts_unchanged(amt, agorot):
    assert parse_amount_agorot(amt) == agorot


@pytest.mark.parametrize("amt", ["1e9", "100000000.01", "-1e9"])
def test_just_over_cap_still_unreasonable(amt):
    with pytest.raises(ValueError, match="סכום לא סביר"):
        parse_amount_agorot(amt)


@pytest.mark.parametrize("amt", ["1e-400", "1E-999999999", "0e400", "0E+999999999", "-0e400"])
def test_tiny_or_zero_with_huge_exponent_is_zero_not_crash(amt):
    assert parse_amount_agorot(amt) == 0


@pytest.mark.parametrize("amt", HUGE)
def test_csv_row_rejected_rest_imported(amt):
    r = csv_import.parse(HDR + f"2002,יוסי לוי,052-1234567,{amt}\n2003,רות לוי,053-1234567,300\n")
    assert [i.number for i in r.invoices] == ["2001", "2003"]
    assert [e["row"] for e in r.errors] == [3]


def test_csv_row_error_names_the_value():
    r = csv_import.parse(HDR + "2002,יוסי לוי,052-1234567,1e400\n")
    assert "1e400" in r.errors[0]["error"] and "סכום" in r.errors[0]["error"]


@pytest.mark.parametrize("path", ["/import/csv", "/settings/source/csv"])
@pytest.mark.parametrize("amt", ["1e400", "1E+999999999"])
def test_http_import_200_with_row_error(svc, api, path, amt):
    r = api.post(path, content=(HDR + f"2002,יוסי לוי,052-1234567,{amt}\n").encode())
    assert r.status_code == 200, r.text
    assert r.json()["imported"] == 1
    if path == "/import/csv":   # /settings/source/csv מחזיר סיכום בלי פירוט השורות
        assert r.json()["errors"][0]["row"] == 3
    assert svc.db.one("SELECT count(*) n FROM invoices")["n"] == 1


def test_huge_exponent_in_paid_column_is_row_error(svc, api):
    body = "מספר מסמך,שם לקוח,טלפון,סכום,שולם\n2001,דנה כהן,050-1234567,1200,0\n2002,יוסי לוי,052-1234567,900,1e400\n"
    r = api.post("/import/csv", content=body.encode())
    assert r.status_code == 200 and r.json()["imported"] == 1 and r.json()["errors"][0]["row"] == 3


@pytest.mark.parametrize("amt", ["1e400", "1E+999999999"])
def test_api_document_with_huge_exponent_is_malformed_not_crash(svc, fake_gi, amt):
    fake_gi.docs[:] = [gi_doc(1), gi_doc(2, amount=amt)]
    svc.sync()
    assert [r["number"] for r in svc.db.q("SELECT number FROM invoices")] == ["1001"]
    body = svc.db.one("SELECT body FROM messages WHERE intent='doc_malformed'")["body"]
    assert "1002" in body and "(סכום או תאריך)" in body
