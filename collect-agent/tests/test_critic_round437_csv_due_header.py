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


@pytest.mark.xfail(strict=True, reason="VVVVVVV: «תאריך פירעון» לא ממופה ל-due")
@pytest.mark.parametrize("head", ["תאריך פירעון", "מועד פירעון"])
def test_due_header_pirayon_recognized(svc, head):
    _setup(svc)
    csv_ = f"מספר חשבונית,שם לקוח,טלפון,סכום,{head}\n5001,דנה כהן,050-1234567,1200,01/10/2026\n"
    r = svc.import_csv(csv_.encode())
    assert r["imported"] == 1
    assert _dues(svc)["5001"] == "2026-10-01"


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
