"""מבקר 489 · YYYYYYYYY: אותה חשבונית ב-CSV עם ובלי אפס מוביל («01001» / «1001») ⇒ חוב כפול בתזכורת ללקוח.

תוכנת הנהלת החשבונות מייצאת מספר מסמך כטקסט («01001»). בעל העסק פותח את הקובץ הבא ב-Excel ושומר — Excel
מוחק את האפס («1001»; אותו דפוס שכבר מטופל בטלפונים, `_EXCEL_NUM_PHONE`). `service.import_csv` מזהה
חשבונית לפי המחרוזת המדויקת ⇒ נוצרת חשבונית פתוחה שנייה לאותו חוב, והתזכורת המאוחדת דורשת מהלקוח
«חשבוניות 01001, 1001 (סה"כ 1,600 ₪)» במקום 800 ₪. מצופה: מספר מסמך מספרי מנורמל (או התאמה מסומנת
לבדיקת בעל העסק) — לא חשבונית שנייה שנכנסת לתזכורת.
"""
from dataclasses import replace

H = "מספר מסמך,שם לקוח,טלפון,מייל,סכום,סטטוס,תאריך,תאריך לתשלום\n"


def _imp(svc, num):
    svc.import_csv((H + f"{num},דנה כהן,050-1234567,d@x.example,800,פתוח,01/10/26,15/10/26\n").encode())


def test_excel_stripped_leading_zero_not_double_debt(svc):
    svc.s = replace(svc.s, source_system="csv")
    _imp(svc, "01001")   # ייצוא מקורי מהנהלת החשבונות
    _imp(svc, "1001")    # אותו קובץ אחרי פתיחה ושמירה ב-Excel
    svc.plan()
    bodies = [r["body"] for r in svc.db.q("SELECT body FROM reminders")]
    assert bodies and not any("1,600" in b for b in bodies), bodies
    assert svc.db.one("SELECT COUNT(*) n FROM invoices WHERE status='open'")["n"] == 1


# ---------- מנהל 743: התיקון — `service._csv_leading_zero_aliases` ----------

def _row(num, name="דנה כהן", phone="050-1234567", mail="d@x.example", amount="800", status="פתוח"):
    return f"{num},{name},{phone},{mail},{amount},{status},01/10/26,15/10/26\n"


def _csv(svc, *rows):
    svc.s = replace(svc.s, source_system="csv")
    return svc.import_csv((H + "".join(rows)).encode())


def _open(svc):
    return [(r["number"], r["amount_agorot"]) for r in
            svc.db.q("SELECT number, amount_agorot FROM invoices WHERE status='open' ORDER BY number")]


def test_reverse_direction_and_report(svc):
    """קודם הקובץ מ-Excel («1001»), אחר כך הייצוא המקורי («01001») ⇒ אותה חשבונית; ההתאמה מדווחת."""
    _csv(svc, _row("1001"))
    out = _csv(svc, _row("01001", amount="500"))
    assert _open(svc) == [("1001", 50000)]          # הסכום התעדכן באותה חשבונית
    assert out["number_aliases"] == [{"file": "01001", "existing": "1001"}]
    assert svc.db.one("SELECT COUNT(*) n FROM audit WHERE action='csv_number_leading_zero_matched'")["n"] == 1


def test_no_alias_reported_on_exact_match(svc):
    _csv(svc, _row("01001"))
    assert _csv(svc, _row("01001"))["number_aliases"] == []
    assert _open(svc) == [("01001", 80000)]


def test_paid_row_without_zero_closes_existing(svc):
    """«1001 · שולם» אחרי Excel סוגר את «01001» — קודם החוב נשאר פתוח."""
    _csv(svc, _row("01001"))
    out = _csv(svc, _row("1001", status="שולם"))
    assert out["closed"] == 1 and _open(svc) == []


def test_both_numbers_in_same_file_stay_separate(svc):
    """שני המספרים באותו קובץ ⇒ שתי חשבוניות נפרדות (אין מה ש-Excel מחק)."""
    out = _csv(svc, _row("01001"), _row("1001", amount="300"))
    assert _open(svc) == [("01001", 80000), ("1001", 30000)] and out["number_aliases"] == []
    out = _csv(svc, _row("01001"), _row("1001", amount="300"))
    assert _open(svc) == [("01001", 80000), ("1001", 30000)] and out["number_aliases"] == []


def test_existing_pair_blocks_third_variant(svc):
    """שני מספרים קיימים מתאימים («01001» + «1001») ⇒ «001001» לא מנוחש."""
    _csv(svc, _row("01001"), _row("1001", amount="300"))
    out = _csv(svc, _row("001001", amount="200"))
    assert len(_open(svc)) == 3 and out["number_aliases"] == []


def test_different_customer_not_merged(svc):
    """לקוח אחר (שם, טלפון ומייל שונים) ⇒ לא ממזגים — חשבונית של אדם אחד לא עוברת לאחר."""
    _csv(svc, _row("01001"))
    out = _csv(svc, _row("1001", name="יוסי לוי", phone="052-7654321", mail="y@x.example"))
    assert len(_open(svc)) == 2 and out["number_aliases"] == []


def test_same_name_new_phone_is_merged(svc):
    _csv(svc, _row("01001"))
    out = _csv(svc, _row("1001", phone="052-7654321", mail=""))
    assert len(_open(svc)) == 1 and len(out["number_aliases"]) == 1


def test_non_numeric_number_not_merged(svc):
    """רק מספר שכולו ספרות: «A01001» ו-«A1001» הם שני מסמכים."""
    _csv(svc, _row("A01001"))
    out = _csv(svc, _row("A1001"))
    assert len(_open(svc)) == 2 and out["number_aliases"] == []


def test_two_file_numbers_to_one_existing_not_merged(svc):
    """שני מספרים בקובץ שמתאימים לאותו קיים ⇒ אף אחד לא מנוחש."""
    _csv(svc, _row("01001"))
    out = _csv(svc, _row("1001"), _row("001001", amount="300"))
    assert len(_open(svc)) == 3 and out["number_aliases"] == []


def test_http_response_reports_alias(svc):
    from fastapi.testclient import TestClient

    from app.main import create_app
    from tests.conftest import AUTH, OWNER_TOKEN
    svc.s = replace(svc.s, source_system="csv")
    api = TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)
    assert api.post("/settings/source/csv", content=(H + _row("01001")).encode()).json()["number_aliases"] == []
    r = api.post("/settings/source/csv", content=(H + _row("1001")).encode())
    assert r.status_code == 200, r.text
    assert r.json()["number_aliases"] == [{"file": "1001", "existing": "01001"}]
    assert _open(svc) == [("01001", 80000)]
