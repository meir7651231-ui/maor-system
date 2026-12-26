"""H10 · R4 (מחקר אונבורדינג 17.12, `team/research-onboarding-friction.md` §4, פער G6): בסנכרון הראשון בעל העסק
צריך לראות **כמה** חשבוניות פתוחות יש עם נייד, עם מייל בלבד, ובלי פרטי קשר בכלל — אחרת הוא רואה «פחות תזכורות» ולא
יודע למה («גבי לא עובד אצלי»). מקור: מסמכים ב-morning בלי טלפון/מייל אפשריים (§1.3).

השרת: `CollectService.contact_coverage()` + `GET /contact-coverage` + שדה `contacts` בתוצאת ייבוא ה-CSV. הכללים זהים
לבניית התזכורת: SMS רק לנייד ישראלי תקין (קווי ⇒ לא), מייל רק לכתובת תקינה. מספרים בלבד, בלי PII. mock בלבד."""
from __future__ import annotations

import json

from fastapi.testclient import TestClient

from app.main import create_app
from tests.conftest import AUTH, OWNER_TOKEN, gi_doc


def _doc(i, phone, emails, client_id=None):
    d = gi_doc(i, phone=phone, client_id=client_id or f"cl{i}", name=f"לקוח {i}")
    d["client"]["emails"] = emails
    return d


def _api(svc, fake_gi, docs):
    fake_gi.docs[:] = docs
    api = TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)
    assert api.post("/sync").status_code == 200
    return api


def test_coverage_counts_per_open_invoice(svc, fake_gi):
    api = _api(svc, fake_gi, [
        _doc(1, "050-1234567", ["a@example.com"]),    # נייד (גם מייל) ⇒ sms
        _doc(2, "052-7654321", []),                   # נייד בלבד ⇒ sms
        _doc(3, "03-5555555", ["c@example.com"]),     # קווי + מייל ⇒ מייל בלבד
        _doc(4, "", ["d@example.com"]),               # מייל בלבד
        _doc(5, "03-5555556", []),                    # קווי בלבד ⇒ אין (SMS לא יוצא לקווי)
        _doc(6, "", ["not-an-email"]),                # מייל פסול ⇒ אין
        _doc(7, "", []),                              # כלום
    ])
    got = api.get("/contact-coverage").json()
    assert got == {"invoices": 7, "sms": 2, "email_only": 2, "none": 3, "sms_waiting": 0}, got
    assert got == svc.contact_coverage()


def test_counts_invoices_not_customers(svc, fake_gi):
    """«מתוך N חשבוניות פתוחות» — שתי חשבוניות של אותו לקוח בלי פרטי קשר = 2."""
    api = _api(svc, fake_gi, [_doc(1, "", [], "same"), _doc(2, "", [], "same")])
    assert svc.db.one("SELECT COUNT(*) n FROM customers")["n"] == 1
    assert api.get("/contact-coverage").json()["none"] == 2


def test_closed_invoices_not_counted(svc, fake_gi):
    api = _api(svc, fake_gi, [_doc(1, "050-1234567", []), _doc(2, "", [])])
    fake_gi.docs[:] = [fake_gi.docs[0]]                         # 2 נסגרה במקור (שולמה)
    api.post("/sync")
    assert api.get("/contact-coverage").json() == \
        {"invoices": 1, "sms": 1, "email_only": 0, "none": 0, "sms_waiting": 0}


def test_empty_db(svc):
    api = TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)
    assert api.get("/contact-coverage").json() == \
        {"invoices": 0, "sms": 0, "email_only": 0, "none": 0, "sms_waiting": 0}


def test_no_pii_and_requires_auth(svc, fake_gi):
    _api(svc, fake_gi, [_doc(1, "050-1234567", ["a@example.com"])])
    raw = json.dumps(svc.contact_coverage(), ensure_ascii=False)
    assert "050" not in raw and "@" not in raw and "לקוח" not in raw
    bare = TestClient(create_app(svc, owner_token=OWNER_TOKEN))
    assert bare.get("/contact-coverage").status_code in (401, 403)


def test_csv_import_reports_coverage(svc):
    body = ("number,client,phone,email,amount,due\n5,A,0501234567,,10,2026-12-01\n"
            "6,B,03-5555555,b@example.com,20,2026-12-01\n")
    r = svc.import_csv(body.encode())
    assert r["contacts"] == {"invoices": 2, "sms": 1, "email_only": 1, "none": 0, "sms_waiting": 0}, r["contacts"]
