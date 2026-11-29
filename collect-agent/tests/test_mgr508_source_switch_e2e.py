"""מנהל 508 (בדיקות, «הבא» 2 מאז 506): מעבר מקור מקצה לקצה דרך ה-HTTP API בלבד — כולל ההודעה של 506.

506 בדק את `source_switch_preview` כפונקציה טהורה ואת `_adopt_for_csv` ישירות. כאן: מה שבעל העסק רואה במסך
(`GET /settings` ⇒ `source.switch_preview`) לפני השמירה = מה שהשמירה (`PUT /settings`) והסנכרון (`POST /sync`)
עושים בפועל, בשני הכיוונים, וגם: בלי PII בתצוגה, ושום חשבונית לא נסגרת/נספרת «נגבה» בגלל המעבר.
"""
from __future__ import annotations

import json
from datetime import datetime

from app.policy import TZ
from tests.conftest import gi_doc
from tests.test_e2e import build

H = "מספר חשבונית,שם לקוח,טלפון,סכום,תאריך לתשלום\n"
NOW = datetime(2026, 10, 12, 10, 0, tzinfo=TZ)   # יום שני, בתוך החלון


def _docs():
    return [gi_doc(i, phone=f"050-000000{i}") for i in range(1, 5)]   # 1001..1004


def _preview(api):
    r = api.get("/settings")
    assert r.status_code == 200, r.text
    return r.json()["source"]


def _open(svc):
    return svc.db.q("SELECT id, number, source, external_id, adopted_from FROM invoices WHERE status='open'")


def _put_source(api, system):
    r = api.put("/settings", json={"source": {"system": system}})
    assert r.status_code == 200, r.text


def test_preview_is_counts_only_no_pii():
    api, svc, _, _ = build(_docs(), NOW)
    assert api.post("/sync").status_code == 200
    src = _preview(api)
    assert src["system"] == "greeninvoice"
    p = src["switch_preview"]
    assert "greeninvoice" not in p                                       # המקור הנוכחי — אין מעבר
    assert set(p) == {"csv", "icount", "rivhit", "ezcount"}
    assert all(type(v) is int for v in p.values())                       # ספירות בלבד
    blob = str(p)
    assert "1001" not in blob and "050" not in blob and "דנה" not in blob


def test_api_to_csv_preview_equals_adopted_over_http():
    api, svc, _, _ = build(_docs(), NOW)
    api.post("/sync")
    want = _preview(api)["switch_preview"]["csv"]
    assert want == 4
    _put_source(api, "csv")
    rows = _open(svc)
    assert len(rows) == want
    assert all(r["source"] == "csv" and r["adopted_from"] == "greeninvoice" for r in rows)
    audit = svc.db.one("SELECT detail FROM audit WHERE action='api_invoices_adopted_by_csv'")
    assert audit and json.loads(audit["detail"])["invoices"] == want
    after = _preview(api)
    assert after["system"] == "csv" and "csv" not in after["switch_preview"]
    assert after["switch_preview"]["greeninvoice"] == want               # הכיוון ההפוך — אותן חשבוניות
    assert svc.dashboard()["totals"]["collected_agorot"] == 0


def test_round_trip_csv_back_to_api_preview_matches_sync_outcome():
    """GI ⇒ CSV (+ חוב ישן רק בקובץ) ⇒ GI. כל חשבונית שהתצוגה ספרה «תיבדק מול חשבונית ירוקה» — אחרי הסנכרון
    הראשון היא חזרה ל-API או מסומנת לבדיקה עם כרטיס. אף אחת לא נסגרה, אף שקל לא נספר «נגבה»."""
    api, svc, fake, _ = build(_docs(), NOW)
    api.post("/sync")
    _put_source(api, "csv")
    r = api.post("/settings/source/csv", content=(H + "9999,רון לוי,050-0000099,700,2026-10-05\n").encode())
    assert r.status_code == 200 and r.json()["imported"] == 1, r.text
    want = _preview(api)["switch_preview"]["greeninvoice"]
    assert want == 5                                                     # 4 מאומצות + 9999 מהקובץ
    before = {r["number"] for r in _open(svc)}
    _put_source(api, "greeninvoice")
    assert api.post("/sync").status_code == 200
    rows = {r["number"]: r for r in _open(svc)}
    assert set(rows) == before                                           # שום חשבונית לא נסגרה במעבר
    back = [n for n, r in rows.items() if r["source"] != "csv" and r["adopted_from"] is None]
    flagged = [n for n, r in rows.items() if r["adopted_from"]]
    assert sorted(back) == ["1001", "1002", "1003", "1004"]
    assert flagged == ["9999"]
    assert len(back) + len(flagged) == want
    card = svc.db.q("SELECT body FROM messages WHERE intent='csv_not_in_source' AND needs_owner=1")
    assert len(card) == 1 and "9999" in card[0]["body"]
    assert svc.dashboard()["totals"]["collected_agorot"] == 0
    assert "greeninvoice" not in _preview(api)["switch_preview"]


def test_api_to_api_preview_counts_and_closes_nothing():
    """GI ⇒ iCount בלי חיבור: התצוגה סופרת את כל הפתוחות; השמירה לא סוגרת דבר (אין סנכרון ⇒ «לא מחובר»)."""
    api, svc, _, _ = build(_docs(), NOW)
    api.post("/sync")
    want = _preview(api)["switch_preview"]["icount"]
    assert want == 4
    _put_source(api, "icount")
    assert len(_open(svc)) == 4
    src = _preview(api)
    assert src["system"] == "icount" and src["switch_preview"]["greeninvoice"] == 0   # כולן כבר של GI
    assert svc.dashboard()["totals"]["collected_agorot"] == 0
