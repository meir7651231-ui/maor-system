"""מנהל 831 — `/dashboard` קרס (500, `KeyError: 8`) כשלקוח חדש נכתב באמצע הקריאה.

ה-CI על `1bdae6e5` (מנהל 830) נפל ב-`web/e2e/app-csv-fresh.mjs`: ייבוא CSV רץ במקביל ל-`GET /dashboard`.
הדשבורד נבנה מכמה שאילתות נפרדות (חסימות לכל לקוח ⇒ ואז החשבוניות); ה-lock של ה-DB נלקח לכל שאילתה לחוד,
ולכן כתיבה של thread אחר נכנסה ביניהן: החשבונית של הלקוח החדש כבר נראתה, והלקוח עצמו לא היה במפת החסימות
⇒ `blocks[r["customer_id"]]` ⇒ KeyError ⇒ 500 ומסך «שגיאה» לבעל העסק מיד אחרי ייבוא.

התיקון: כל הדשבורד נקרא תחת ה-lock של ה-DB (RLock) — תמונה אחת עקבית; הכותב ממתין עד שהקריאה מסתיימת.
"""
from __future__ import annotations

import inspect
import threading

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.service import CollectService
from tests.conftest import AUTH, OWNER_TOKEN


def _racing_writer(svc, monkeypatch, *, after: str):
    """עוטף את `after` (שיטה של השירות) כך שמיד אחריה thread אחר מוסיף לקוח + חשבונית — בדיוק החלון של הבאג."""
    state: dict = {"fired": False, "blocked": None, "thread": None}
    real = getattr(svc, after)

    def write():
        with svc.db.batch():
            cid = svc.db.x("INSERT INTO customers(external_id,name,phone,email) VALUES(?,?,?,?)",
                           ("race-c", "לקוחה חדשה", "050-9998877", "new@example.com"))
            svc.db.x("INSERT INTO invoices(external_id,number,doc_type,amount_agorot,currency,issued,due,"
                     "customer_id,status,source) VALUES('race-i','9001',305,50000,'ILS','2026-10-01',"
                     "'2026-10-15',?,'open','csv')", (cid,))

    def wrapped(*a, **k):
        out = real(*a, **k)
        if not state["fired"]:
            state["fired"] = True
            t = threading.Thread(target=write, daemon=True)
            state["thread"] = t
            t.start()
            t.join(timeout=0.5)
            state["blocked"] = t.is_alive()   # True ⇒ הכותב ממתין ל-lock (התיקון); False ⇒ נכנס באמצע
        return out

    monkeypatch.setattr(svc, after, wrapped)
    return state


@pytest.mark.parametrize("view", [None, "list"])
@pytest.mark.parametrize("after", ["_customer_blocks", "email_states", "dispatch_hold"])
def test_dashboard_survives_customer_written_mid_read(svc, monkeypatch, view, after):
    svc.sync()
    before = {r["invoice_id"] for r in svc.dashboard()["invoices"]}
    state = _racing_writer(svc, monkeypatch, after=after)
    dash = svc.dashboard(view)                       # לפני התיקון: KeyError
    assert state["fired"] and state["blocked"], "הכותב נכנס באמצע קריאת הדשבורד — אין תמונה עקבית"
    # התמונה שחזרה היא זו שלפני הכתיבה — בשלמותה
    assert {r["invoice_id"] for r in dash["invoices"]} == before
    state["thread"].join(timeout=5)
    assert not state["thread"].is_alive(), "הכותב נשאר תקוע — ה-lock לא שוחרר"
    after_rows = svc.dashboard(view)["invoices"]
    new = [r for r in after_rows if r["number"] == "9001"]
    assert len(new) == 1 and new[0]["customer"] == "לקוחה חדשה" and new[0]["customer_block"] is None


def test_dashboard_http_no_500_when_import_races(svc, monkeypatch):
    svc.sync()
    api = TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)
    state = _racing_writer(svc, monkeypatch, after="_customer_blocks")
    r = api.get("/dashboard")
    assert r.status_code == 200, r.text
    assert state["fired"]
    state["thread"].join(timeout=5)
    r2 = api.get("/dashboard?view=list")
    assert r2.status_code == 200 and any(x["number"] == "9001" for x in r2.json()["invoices"])


def test_lock_released_when_dashboard_raises(svc, monkeypatch):
    """כשל בתוך הדשבורד לא משאיר את ה-DB נעול (אחרת כל כתיבה אחריו נתקעת)."""
    svc.sync()
    monkeypatch.setattr(svc, "email_states", lambda: (_ for _ in ()).throw(RuntimeError("boom")))
    with pytest.raises(RuntimeError):
        svc.dashboard()
    done = threading.Event()
    t = threading.Thread(target=lambda: (svc.db.q("SELECT 1"), done.set()), daemon=True)
    t.start()
    assert done.wait(5), "ה-lock נשאר תפוס אחרי חריגה"


def test_source_guard_dashboard_reads_under_db_lock():
    src = inspect.getsource(CollectService.dashboard)
    assert "with self.db.lock:" in src, "הדשבורד חייב להיקרא תחת ה-lock של ה-DB (תמונה עקבית אחת)"
