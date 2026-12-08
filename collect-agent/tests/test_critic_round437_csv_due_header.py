"""מבקר סבב 437 · VVVVVVV — ייבוא CSV: «תאריך פירעון» / «מועד פירעון» (השם המקובל בייצוא הנהלת חשבונות
בישראל) לא מזוהה כעמודת מועד ⇒ הייבוא מצליח בשקט (imported=2, errors=[]), `due` נשאר NULL וללקוח לא
יוצאת אף תזכורת — בעל העסק לומד על זה רק מהתראת «בלי מועד» פר-חשבונית אחרי התכנון.
בעלים: גבי חיבורים · `app/csv_import.py` → `COLUMNS["due"]`.
בקרות: «תאריך לתשלום» ⇒ מועד + תזכורת; אותו לקוח בשני מטבעות ⇒ תזכורת אחת במטבע הוותיק בלבד.
"""
from dataclasses import replace
from datetime import timedelta

import pytest


def _setup(svc):
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat(),
                    source_system="csv")


def _dues(svc):
    return {r["number"]: r["due"] for r in svc.db.q("SELECT number, due FROM invoices")}


# מנהל 681: תוקן (COLUMNS["due"]) ⇒ ה-xfail של המבקר הוסר; הורחב לכתיב חסר ולשמות נוספים.
@pytest.mark.parametrize("head", ["תאריך פירעון", "מועד פירעון", "תאריך פרעון", "מועד פרעון", "מועד לתשלום",
                                  "לתשלום עד", "תאריך אחרון לתשלום", "Payment Due", "Payment Due Date", "Pay By",
                                  " תאריך פירעון "])
def test_due_header_pirayon_recognized(svc, head):
    _setup(svc)
    csv_ = f"מספר חשבונית,שם לקוח,טלפון,סכום,{head}\n5001,דנה כהן,050-1234567,1200,01/10/2026\n"
    r = svc.import_csv(csv_.encode())
    assert r["imported"] == 1
    assert _dues(svc)["5001"] == "2026-10-01"
    assert r["no_due"] == []
    assert svc.plan()                      # יוצאת תזכורת
    assert not svc.db.q("SELECT 1 FROM messages WHERE intent='no_due_date'")


def test_control_due_header_known(svc):
    _setup(svc)
    csv_ = "מספר חשבונית,שם לקוח,טלפון,סכום,תאריך לתשלום\n5001,דנה כהן,050-1234567,1200,01/10/2026\n"
    svc.import_csv(csv_.encode())
    assert _dues(svc)["5001"] == "2026-10-01"
    assert svc.plan()


def test_control_two_currencies_one_reminder(svc):
    _setup(svc)
    csv_ = ("מספר חשבונית,שם לקוח,טלפון,סכום,מטבע,תאריך לתשלום\n"
            "5001,דנה כהן,050-1234567,1200,ILS,01/10/2026\n"
            "5002,דנה כהן,050-1234567,300,USD,05/10/2026\n")
    assert svc.import_csv(csv_.encode())["imported"] == 2
    rids = svc.plan()
    assert len(rids) == 1
    inv = {r["id"]: r["currency"] for r in svc.db.q("SELECT id, currency FROM invoices")}
    assert {inv[i] for i in svc.reminder_invoice_ids(rids[0])} == {"ILS"}


# ── מנהל 681: מה שנשאר בלי מועד — מדווח בתוצאת הייבוא (no_due), לא רק בהתראה אחרי התכנון ──
@pytest.mark.parametrize("head", ["תאריך תשלום", "תאריך משלוח", "הערות"])
def test_ambiguous_or_unknown_header_stays_unmapped_and_is_reported(svc, head):
    """«תאריך תשלום» עמום (היום שבו שולם?) ⇒ לא מנחשים מועד; הייבוא אומר אילו חשבוניות נשארו בלי מועד."""
    _setup(svc)
    csv_ = f"מספר חשבונית,שם לקוח,טלפון,סכום,{head}\n5001,דנה כהן,050-1234567,1200,01/10/2026\n"
    r = svc.import_csv(csv_.encode())
    assert r["imported"] == 1
    assert _dues(svc)["5001"] is None
    assert r["no_due"] == ["5001"]


def test_no_due_lists_only_rows_without_due(svc):
    _setup(svc)
    csv_ = ("מספר חשבונית,שם לקוח,טלפון,סכום,תאריך פירעון\n"
            "5001,דנה כהן,050-1234567,1200,01/10/2026\n"
            "5002,רון לוי,050-7654321,300,\n")
    r = svc.import_csv(csv_.encode())
    assert r["imported"] == 2
    assert r["no_due"] == ["5002"]


def test_issued_only_is_estimated_not_no_due(svc):
    """יש תאריך מסמך ואין מועד ⇒ הנפקה+30 (due_estimated) — זה לא «בלי מועד»."""
    _setup(svc)
    csv_ = "מספר חשבונית,שם לקוח,טלפון,סכום,תאריך\n5001,דנה כהן,050-1234567,1200,01/09/2026\n"
    r = svc.import_csv(csv_.encode())
    assert r["no_due"] == []
    assert _dues(svc)["5001"] == "2026-10-01"
    assert svc.db.one("SELECT due_estimated FROM invoices WHERE number='5001'")["due_estimated"] == 1


def test_due_wins_over_issued_when_both_present(svc):
    """«תאריך» + «תאריך פירעון» באותו קובץ ⇒ המועד מהעמודה, לא הנפקה+30 (קודם: מוערך בשקט)."""
    _setup(svc)
    csv_ = ("מספר חשבונית,שם לקוח,טלפון,סכום,תאריך,תאריך פירעון\n"
            "5001,דנה כהן,050-1234567,1200,01/09/2026,15/09/2026\n")
    svc.import_csv(csv_.encode())
    row = svc.db.one("SELECT due, due_estimated FROM invoices WHERE number='5001'")
    assert (row["due"], row["due_estimated"]) == ("2026-09-15", 0)


# ── מנהל 682: `no_due` חייב להגיע גם דרך ה-HTTP. ב-681 הוא נבנה ב-`service.import_csv` ונבדק שם, אבל
# `POST /settings/source/csv` בונה את התשובה שדה-שדה ולא העביר אותו ⇒ `api.ts` הכריז על שדה שהשרת לא שולח,
# והמסך לא היה מציג אזהרה לעולם. נתפס ב-e2e `web/e2e/app-csv-no-due.mjs`.
def _http(svc):
    from fastapi.testclient import TestClient

    from app.main import create_app
    from tests.conftest import AUTH, OWNER_TOKEN
    return TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)


def test_http_import_returns_no_due(svc):
    _setup(svc)
    csv_ = ("מספר חשבונית,שם לקוח,טלפון,סכום,תאריך פירעון\n"
            "5001,דנה כהן,050-1234567,1200,01/10/2026\n"
            "5002,יוסי לוי,050-7654321,300,\n")
    r = _http(svc).post("/settings/source/csv", content=csv_.encode())
    assert r.status_code == 200, r.text
    assert r.json()["imported"] == 2
    assert r.json()["no_due"] == ["5002"]


def test_http_import_no_due_empty_list_when_all_have_due(svc):
    _setup(svc)
    csv_ = "מספר חשבונית,שם לקוח,טלפון,סכום,תאריך פירעון\n5001,דנה כהן,050-1234567,1200,01/10/2026\n"
    r = _http(svc).post("/settings/source/csv", content=csv_.encode())
    assert r.status_code == 200, r.text
    assert r.json()["no_due"] == []
