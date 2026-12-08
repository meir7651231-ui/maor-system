"""מבקר סבב 454 · MMMMMMMM, NNNNNNNN פתוחים. תחום חדש — פורמטי סכום בייבוא CSV ומספרי טלפון/מייל בכניסה:
נקי: 10 פורמטי טלפון (+972 / 00972 / רווחים / סוגריים / סימן RLM) ⇒ אותה לקוחה; מייל דרך ה-webhook עובר `parse_address`;
«nan» / «9.72501E+11» / «1.200,50» ⇒ השורה נדחית עם שגיאה ברורה, שאר הקובץ נקלט (200, `errors`).
OOOOOOOO — תא סכום אחד עם מעריך ענק («1e400», «1E+999999999» — Excel/הקלדה) ⇒ `decimal.InvalidOperation` (לא
ValueError) ⇒ **כל** הייבוא נופל ב-500 בלי הודעה
(`parse` מדלג רק על ValueError בשורה; `/import/csv` ו-`/settings/source/csv`
תופסים רק ValueError / UnicodeDecodeError). אף שורה לא נקלטת ובעל העסק לא יודע איזו שורה. סכום פגום אחר ⇒ השורה נדחית.
בעלים: גבי חיבורים · `app/csv_import.py` → `_amount_cell` / `_agorot` (Decimal עם מעריך ענק).
הצעה: לתפוס `decimal.InvalidOperation` (ArithmeticError) ⇒ ValueError «סכום לא סביר: '<ערך>'».
"""
import pytest
from fastapi.testclient import TestClient

from app import csv_import
from app.main import create_app
from tests.conftest import AUTH, OWNER_TOKEN

HDR = "מספר מסמך,שם לקוח,טלפון,יתרה לתשלום\n2001,דנה כהן,050-1234567,1200\n"


@pytest.fixture
def api(svc):
    return TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH, raise_server_exceptions=False)


@pytest.mark.xfail(strict=True, reason="OOOOOOOO: מעריך ענק ⇒ InvalidOperation מפיל את כל הקובץ")
@pytest.mark.parametrize("amt", ["1e400", "1E+999999999"])
def test_huge_exponent_row_error(amt):
    r = csv_import.parse(HDR + f"2002,יוסי לוי,052-1234567,{amt}\n")
    assert len(r.invoices) == 1 and [e["row"] for e in r.errors] == [3]


@pytest.mark.xfail(strict=True, reason="OOOOOOOO: /import/csv ⇒ 500 במקום ייבוא עם שגיאת שורה")
@pytest.mark.parametrize("path", ["/import/csv", "/settings/source/csv"])
def test_huge_exponent_http_row_error(svc, api, path):
    r = api.post(path, content=(HDR + "2002,יוסי לוי,052-1234567,1e400\n").encode())
    assert r.status_code == 200 and r.json()["imported"] == 1


@pytest.mark.parametrize("amt", ["9.72501E+11", "nan", "1.200,50"])
def test_control_bad_amount_row_error(svc, api, amt):
    r = api.post("/import/csv", content=(HDR + f"2002,יוסי לוי,052-1234567,\"{amt}\"\n").encode())
    assert r.status_code == 200 and r.json()["imported"] == 1 and r.json()["errors"][0]["row"] == 3
