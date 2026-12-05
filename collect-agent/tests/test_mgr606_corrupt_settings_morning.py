"""מנהל 606 · שרת/עמידות («הבא (4)» של 605): JSON שמור ב-`settings_api` וב-`morning`.

באגים שנסגרו:
1. 🔴 `load_overrides` פענח את כל `business_settings` ב-json.loads אחד — שורה פגומה אחת (JSON שבור / מקונן-עמוק)
   ⇒ חריגה ב-`CollectService.__init__` ⇒ **כל האפליקציה למטה** (כל בקשה, cron הבוקר, ריצת השליחה).
2. 🔴 `overlay` — ערך שמור מסוג זר (רשימה ב-business_name) או שנכשל בוולידציה של Settings (payment_link http,
   sms_sender_id עברי) ⇒ אותה נפילה באתחול. עכשיו: המפתח הפגום חוזר לברירת המחדל ומדווח ב-`corrupt_settings`.
3. 🟠 `morning_runs.summary` פגום ⇒ ריצת-בוקר חוזרת באותו יום ו-`morning.check()` (הניטור) נפלו.
4. 🟠 סימון `csv_last_import` פגום ⇒ `_csv_freshness` נפל ⇒ סיכום הבוקר ו-/api/status נפלו.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import morning, settings_api
from app.config import load_settings
from app.main import create_app
from app.service import CollectService
from tests.conftest import OWNER_TOKEN

APP = Path(__file__).resolve().parents[1] / "app"
JUNK = ["{not json", "[" * 5000 + "]" * 5000, '{"a":' * 2000 + "1" + "}" * 2000, "", "\x00"]


def _base():
    return load_settings({"BUSINESS_NAME": "סטודיו מאיר", "SMS_SENDER_ID": "StudioMeir",
                          "PAYMENT_LINK": "https://www.greeninvoice.co.il/pay/studio",
                          "PUBLIC_BASE_URL": "https://gabi.example", "REAL_DATA_ALLOWED": "1"})


def _put(db, key, raw):
    db.x("INSERT INTO business_settings(key,value,updated_at) VALUES(?,?,?) ON CONFLICT(key) "
         "DO UPDATE SET value=excluded.value", (key, raw, "2026-11-08T10:00:00"))


def _new(svc, gi_client, clock):
    return CollectService(_base(), svc.db, gi=gi_client, clock=clock)


@pytest.mark.parametrize("raw", JUNK)
def test_load_overrides_skips_corrupt_row(svc, raw):
    _put(svc.db, "business_name", json.dumps("עסק טוב"))
    _put(svc.db, "email_reply_to", raw)
    bad: list = []
    ov = settings_api.load_overrides(svc.db, bad)
    assert ov["business_name"] == "עסק טוב" and "email_reply_to" not in ov and bad == ["email_reply_to"]


@pytest.mark.parametrize("raw", JUNK)
def test_service_boots_with_corrupt_row(svc, gi_client, clock, raw):
    _put(svc.db, "business_name", json.dumps("עסק טוב"))
    _put(svc.db, "sms_sender_id", raw)
    s2 = _new(svc, gi_client, clock)
    assert s2.s.business_name == "עסק טוב"            # השורות התקינות עדיין חלות
    assert s2.s.sms_sender_id == "StudioMeir"         # הפגומה ⇒ ברירת המחדל מהסביבה
    assert s2.settings_view()["corrupt_settings"] == ["sms_sender_id"]


@pytest.mark.parametrize("key,val", [
    ("business_name", ["x"]), ("business_name", 5), ("holidays", "2026-12-01"), ("holidays", [1, 2]),
    ("sms_two_way", "yes"), ("payment_link", "http://evil.example/pay"), ("sms_sender_id", "שם עברי"),
    ("payment_provider", "paypal"), ("source_system", 7),
])
def test_service_boots_with_invalid_value(svc, gi_client, clock, key, val):
    _put(svc.db, "email_reply_to", json.dumps("ok@studio.example"))
    _put(svc.db, key, json.dumps(val))
    base = _base()
    s2 = _new(svc, gi_client, clock)
    assert getattr(s2.s, key) == getattr(base, key)
    assert s2.s.email_reply_to == "ok@studio.example"
    assert s2.settings_view()["corrupt_settings"] == [key]


def test_valid_overrides_bit_identical(svc, gi_client, clock):
    _put(svc.db, "business_name", json.dumps("עסק טוב"))
    _put(svc.db, "holidays", json.dumps(["2026-12-01"]))
    _put(svc.db, "sms_two_way", json.dumps(True))
    _put(svc.db, "source_system", json.dumps("no-such"))   # לא מוכר ⇒ מתעלמים כמו קודם, לא «פגום»
    s2 = _new(svc, gi_client, clock)
    assert s2.s.business_name == "עסק טוב" and s2.s.holidays == ("2026-12-01",) and s2.s.sms_two_way is True
    assert s2.s.source_system == _base().source_system
    assert "corrupt_settings" not in s2.settings_view()


def test_overlay_report_non_dict():
    b = _base()
    assert settings_api.overlay_report(b, None) == (b, [])     # type: ignore[arg-type]


def test_api_up_with_corrupt_settings(svc, gi_client, clock):
    _put(svc.db, "business_name", "[" * 5000 + "]" * 5000)
    s2 = _new(svc, gi_client, clock)
    c = TestClient(create_app(s2, owner_token=OWNER_TOKEN), raise_server_exceptions=False)
    r = c.get("/api/settings", headers={"authorization": f"Bearer {OWNER_TOKEN}"})
    assert r.status_code == 200 and r.json()["corrupt_settings"] == ["business_name"]
    assert c.get("/settings", headers={"authorization": f"Bearer {OWNER_TOKEN}"}).status_code == 200


# ---- morning ----

def _morning_row(svc, status, summary, at="2026-11-08T07:00:00+02:00", day="2026-11-08"):
    morning._ensure_table(svc.db)
    svc.db.x("INSERT OR REPLACE INTO morning_runs(day,at,status,summary) VALUES(?,?,?,?)", (day, at, status, summary))


@pytest.mark.parametrize("raw", JUNK + ["[1,2]", "null", '"str"'])
def test_morning_rerun_with_corrupt_summary(svc, raw):
    _morning_row(svc, "ok", raw)
    out = morning.run_morning(svc)
    assert out["already_ran"] is True and out["status"] == "ok" and out["summary_corrupt"] is True


def test_morning_rerun_valid_summary_unchanged(svc):
    out1 = morning.run_morning(svc)
    out2 = morning.run_morning(svc)
    assert out2["already_ran"] is True and "summary_corrupt" not in out2
    assert {k: v for k, v in out2.items() if k != "already_ran"} == out1


@pytest.mark.parametrize("status", ["sync_failed", "sync_suspect"])
@pytest.mark.parametrize("raw", JUNK + ['{"sync": [1]}', '{"sync": "x"}'])
def test_check_with_corrupt_summary(svc, status, raw):
    from datetime import datetime

    from app.policy import TZ
    _morning_row(svc, status, raw)
    ok, msg = morning.check(svc.db, now=datetime(2026, 11, 8, 9, 0, tzinfo=TZ))
    assert ok is False and msg


@pytest.mark.parametrize("raw", JUNK + ["5", '["2026-11-08"]', '"not-a-date"', "null"])
def test_csv_freshness_corrupt_stamp(svc, raw):
    _put(svc.db, morning.CSV_LAST_IMPORT_KEY, raw)
    f = morning._csv_freshness(svc)
    assert f["csv_upload_needed"] is True and f["csv_last_import"] is None


def test_csv_freshness_valid_stamp(svc):
    _put(svc.db, morning.CSV_LAST_IMPORT_KEY, json.dumps(svc.clock().isoformat()))
    f = morning._csv_freshness(svc)
    assert f["csv_upload_needed"] is False and f["csv_last_import"] == "2026-11-08"


def test_no_bare_json_loads_in_settings_and_morning():
    for name in ("settings_api.py", "morning.py"):
        src = (APP / name).read_text(encoding="utf-8")
        assert not re.search(r"(?<![\w.])json\.loads\(", src), name
