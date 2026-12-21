"""גבי בדיקות 20.12 (set35 §2) → backend, הוראת Grok 21.12: EZcount סותר את עצמו בהגדרות — «🔌 לא מחובר /
חיבור מפתח… בגרסה הבאה» ומיד «אין סנכרון אוטומטי. מייבאים קובץ CSV». market.md §2.7: ב-EZcount אין API לקריאת
חשבוניות (נשלל סופית) ⇒ אסור להבטיח חיבור מפתח. גם השרת הבטיח: `ezcount_api_key` ב-needs, key_intake
`not_available_stage1`, ו-501 «חיבור מפתח API של EZcount **עדיין** לא פעיל».

עכשיו: `connect="file"` ל-EZcount (ול-CSV) — needs ריק, key_intake=`file_only`, 501 בלי «עדיין»/«API». שאר
המקורות (מפתח) — ביט-זהה. ה-adapter הרדום נשאר (mock בלבד), אבל לא מוצג כאפשרות חיבור.
"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.integrations.sources import KEY_SOURCES, SOURCE_SYSTEMS, public_systems
from app.main import create_app
from tests.conftest import AUTH, OWNER_TOKEN


@pytest.fixture
def api(svc):
    return TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)


def test_registry_ezcount_is_file_only():
    ez = next(s for s in public_systems() if s["key"] == "ezcount")
    assert ez["connect"] == "file" and ez["needs"] == []
    assert "ezcount" not in KEY_SOURCES and "csv" not in KEY_SOURCES
    assert set(KEY_SOURCES) == {"greeninvoice", "icount", "rivhit"}
    assert all(s["connect"] == "key" and s["needs"] for s in public_systems() if s["key"] in KEY_SOURCES)


def test_design_view_ezcount_no_key_promise(api):
    api.put("/settings", json={"source": {"system": "ezcount"}})
    src = api.get("/settings").json()["source"]
    assert src["system"] == "ezcount" and src["connect"] == "file" and src["key_intake"] == "file_only"
    assert src["secrets"] == {}


def test_design_view_key_source_unchanged(api):
    api.put("/settings", json={"source": {"system": "icount"}})
    src = api.get("/settings").json()["source"]
    assert src["connect"] == "key" and src["key_intake"] == "not_available_stage1"
    assert src["secrets"] == {"icount_api_token": "missing"}


def test_key_endpoint_ezcount_says_file_only_not_later(api):
    api.put("/settings", json={"source": {"system": "ezcount"}})
    r = api.post("/settings/source/key", json={"api_token": "x"})
    d = r.json()["detail"]
    assert r.status_code == 501 and "EZcount" in d and "CSV" in d
    assert "עדיין" not in d and "API" not in d


@pytest.mark.parametrize("system", ["greeninvoice", "icount", "rivhit"])
def test_key_endpoint_key_sources_unchanged(api, system):
    api.put("/settings", json={"source": {"system": system}})
    d = api.post("/settings/source/key", json={"api_token": "x"}).json()["detail"]
    assert f"חיבור מפתח API של {SOURCE_SYSTEMS[system].label} עדיין" in d
