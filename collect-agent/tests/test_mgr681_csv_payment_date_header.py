"""מנהל 681 → חיבורים (הכרעה 8.12): «תאריך תשלום» ככותרת CSV — מועד, או היום שבו שולם?

הכרעה שמרנית מהנתונים (ברירת המחדל של 681 — לא ממופה + `no_due` — נשארת בכל ספק):
מועד **רק** כשאין עמודת מועד / סטטוס / «שולם», כל ערך ≥ תאריך המסמך, ולפחות ערך אחד **בעתיד** (תשלום שכבר קרה לא
יכול להיות מחר). אז הייבוא מדווח `due_guessed` (שם העמודה) — בעל העסק רואה שהעמודה פורשה כמועד.
היום בבדיקות: 8.11.2026.
"""
from __future__ import annotations

from dataclasses import replace
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from app import csv_import
from app.main import create_app
from tests.conftest import AUTH, OWNER_TOKEN

TODAY = date(2026, 11, 8)
H = "מספר חשבונית,שם לקוח,טלפון,סכום,תאריך"


def _p(text):
    return csv_import.parse(text, today=TODAY)


def test_future_value_means_due():
    r = _p(f"{H},תאריך תשלום\n5001,דנה,050-1234567,1200,01/10/2026,15/11/2026\n"
           "5002,רון,050-7654321,300,01/09/2026,01/10/2026\n")
    assert r.due_guessed == "תאריך תשלום"
    assert [i.due for i in r.invoices] == [date(2026, 11, 15), date(2026, 10, 1)]


def test_english_payment_date_header():
    r = _p("number,client,phone,amount,payment date\n7,Dana,050-1234567,100,2026-12-01\n")
    assert r.due_guessed == "payment date" and r.invoices[0].due == date(2026, 12, 1)


@pytest.mark.parametrize("csv_,why", [
    (f"{H},תאריך תשלום\n5001,דנה,050-1234567,1200,01/10/2026,20/10/2026\n", "הכול בעבר ⇒ אולי יום התשלום"),
    (f"{H},תאריך תשלום,סטטוס\n5001,דנה,050-1234567,1200,01/10/2026,15/11/2026,פתוח\n", "יש סטטוס"),
    (f"{H},תאריך תשלום,שולם\n5001,דנה,050-1234567,1200,01/10/2026,15/11/2026,0\n", "יש עמודת שולם"),
    (f"{H},תאריך תשלום\n5001,דנה,050-1234567,1200,01/10/2026,15/11/2026\n"
     "5002,רון,050-7654321,300,01/10/2026,01/09/2026\n", "ערך לפני תאריך המסמך"),
    (f"{H},תאריך תשלום\n5001,דנה,050-1234567,1200,01/10/2026,בקרוב\n", "ערך שאינו תאריך"),
])
def test_stays_unmapped_when_in_doubt(csv_, why):
    r = _p(csv_)
    assert r.due_guessed == "", why
    assert all(i.due is None or i.due_estimated for i in r.invoices), why


def test_real_due_column_wins():
    r = _p(f"{H},תאריך פירעון,תאריך תשלום\n5001,דנה,050-1234567,1200,01/10/2026,01/12/2026,15/11/2026\n")
    assert r.due_guessed == "" and r.invoices[0].due == date(2026, 12, 1)


def test_without_today_no_guess():
    r = csv_import.parse(f"{H},תאריך תשלום\n5001,דנה,050-1234567,1200,01/10/2026,15/11/2026\n")
    assert r.due_guessed == ""


@pytest.mark.parametrize("path", ["/import/csv", "/settings/source/csv"])
def test_api_reports_due_guessed(svc, path):
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat(), source_system="csv")
    api = TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)
    body = "מספר חשבונית,שם לקוח,טלפון,סכום,תאריך תשלום\n5001,דנה כהן,050-1234567,1200,15/11/2026\n"
    r = api.post(path, content=body.encode())
    assert r.status_code == 200, r.text
    j = r.json()
    assert j["due_guessed"] == "תאריך תשלום" and j["no_due"] == []
    assert svc.db.one("SELECT due FROM invoices WHERE number='5001'")["due"] == "2026-11-15"
