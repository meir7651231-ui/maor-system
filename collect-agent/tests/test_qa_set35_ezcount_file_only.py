"""QA 20.12 (`team/qa-report-2026-12-20-set35-…` §2) · הוראת Grok: EZcount מסומן בשרת כ**קובץ בלבד**, בלי שדה
מפתח API ובלי הבטחה לחיבור. ל-EZcount אין API לקריאת חשבוניות פתוחות (market.md §2.7, BACKLOG 150).

לפני: `sources.py` EZcount = `kind="api"` + `ezcount_api_key` ⇒ `/settings` הציג `ezcount_api_key: missing`;
ה-501 של `/settings/source/key` אמר «חיבור מפתח API של EZcount עדיין לא פעיל»; `sync()` אמר «לא הוגדר חיבור
ל-EZcount (שלב 1)»; סיכום הבוקר ניסה לסנכרן ⇒ «sync_failed» כל בוקר; באנר «העלו קובץ» לא הופיע.
ה-adapter עצמו נשאר רדום (לקוח מוזרק — בדיקות/דמו)."""
from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient

from app import morning
from app.integrations.sources import SOURCE_SYSTEMS, public_systems
from app.main import create_app
from tests.conftest import AUTH, OWNER_TOKEN


@pytest.fixture
def ez(svc):
    svc.update_settings({"source_system": "ezcount"})
    assert svc.gi is None
    return svc, TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)


def test_registry_is_file_only_without_key_field():
    e = SOURCE_SYSTEMS["ezcount"]
    assert e.kind == "csv" and e.secret_fields == ()
    pub = next(x for x in public_systems() if x["key"] == "ezcount")
    assert pub["kind"] == "csv" and pub["needs"] == []


def test_settings_show_no_key_field_or_promise(ez):
    _svc, api = ez
    src = api.get("/settings").json()["source"]
    assert src["type"] == "csv" and src["secrets"] == {} and src["system"] == "ezcount"
    assert "ezcount_api_key" not in json.dumps(api.get("/settings").json())


def test_key_endpoint_says_file_import_not_coming_soon(ez):
    _svc, api = ez
    r = api.post("/settings/source/key", json={"api_token": "t"})
    d = r.json()["detail"]
    assert r.status_code == 501 and "EZcount" in d and "CSV" in d
    assert "עדיין" not in d and "בגרסה הבאה" not in d


def test_sync_says_file_import(ez):
    svc, _api = ez
    with pytest.raises(RuntimeError) as e:
        svc.sync()
    assert "CSV" in str(e.value) and "לא הוגדר חיבור" not in str(e.value)


def test_csv_import_works_and_freshness_banner_shows(ez):
    svc, api = ez
    body = "מספר חשבונית,שם לקוח,נייד,יתרה לתשלום\n77,דנה,0501234567,500\n"
    assert api.post("/settings/source/csv", content=body.encode()).json()["imported"] == 1
    assert svc._csv_freshness() is not None                      # באנר «העלו קובץ» כמו ב-CSV
    assert "csv_last_import" in morning._summary(svc)


def test_morning_does_not_try_to_sync(ez, monkeypatch):
    svc, _api = ez
    called = []
    monkeypatch.setattr(svc, "sync", lambda: called.append(1) or {})
    out = morning.run_morning(svc, force=True)
    assert called == [] and out["status"] != "sync_failed", out
    if "sync" in out:
        assert out["sync"].get("skipped") is True, out


def test_control_api_sources_unchanged():
    for k in ("greeninvoice", "icount", "rivhit"):
        assert SOURCE_SYSTEMS[k].kind == "api" and SOURCE_SYSTEMS[k].secret_fields
