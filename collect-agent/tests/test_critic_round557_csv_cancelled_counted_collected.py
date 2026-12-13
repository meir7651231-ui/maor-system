"""מבקר סבב 557 (🟡, גבי חיבורים): שורת CSV «מבוטל» סוגרת את החשבונית כאילו שולמה ⇒ «נגבה» ו«שיעור החזר» מנופחים.

[מאומת] מנהל 496 (מבקר 310 R) קבע: חשבונית שבוטלה במקור ⇒ `close_reason='cancelled'` ⇒ 0 ב«נגבה», בגרף 8 השבועות
וב-beta_metrics — אבל רק במסלול ה-API (`_cancelled_at_source` / רענון). מסלול ה-CSV (`_csv_close_paid`, מנהל 374) סוגר
כל מספר ב-`res.closed` — ו-`csv_import.CLOSED_STATUSES` מערבב «שולם» עם «מבוטל» / «מבוטלת» / «בוטלה» / «cancelled» —
ב-`UPDATE … SET status='closed', closed_at=?` **בלי** close_reason ⇒ אותה תוצאה כמו «שולם».
עסק CSV: 1001 פתוחה (1,200 ₪) ⇒ קובץ הבא עם סטטוס «מבוטל» ⇒ status=closed, close_reason=None ⇒ dashboard:
collected_agorot=120000, recovery_rate_pct=100 — הכנסה שלא הייתה, בדיוק R של 310 בצד הקובץ.
מצופה: סטטוס-ביטול בקובץ ⇒ close_reason='cancelled' (collected_of ⇒ 0); «שולם» ⇒ נספר כמו היום.
✓ נבדק בלי ממצא: «שולם» בקובץ ⇒ נסגרת ונספרת; API סטטוס 4 ⇒ cancelled, 0 ב«נגבה» (496).
רכיב: app/service.py → `_csv_close_paid` ; app/csv_import.py → `CLOSED_STATUSES` / `res.closed` (בלי הבחנה שולם/בוטל).
"""
from __future__ import annotations

import pytest

H = "מספר חשבונית,שם לקוח,טלפון,סכום,תאריך לתשלום,סטטוס\n"


def _csv_then(svc, status):
    object.__setattr__(svc.s, "source_system", "csv")
    svc._switch_source("csv")
    svc.import_csv((H + "1001,דנה כהן,050-1234567,1200,2026-10-01,פתוח\n").encode())
    svc.confirm_open_list([x["id"] for x in svc.open_list()["pending"]], [])
    svc.import_csv((H + f"1001,דנה כהן,050-1234567,1200,2026-10-01,{status}\n").encode())
    row = svc.db.one("SELECT status, close_reason FROM invoices WHERE number='1001'")
    return row["status"], row["close_reason"], svc.dashboard()["totals"]["collected_agorot"]


def test_control_csv_paid_counted(svc):
    assert _csv_then(svc, "שולם") == ("closed", None, 120000)


def test_control_api_cancelled_not_collected(svc, fake_gi):
    svc.sync()
    fake_gi.docs[0]["status"] = 4
    svc.sync()
    assert svc.dashboard()["totals"]["collected_agorot"] == 0


@pytest.mark.xfail(strict=True, reason="GGGGGGGGGGGG: CSV «מבוטל» נסגר בלי close_reason ⇒ נספר «נגבה»")
@pytest.mark.parametrize("status", ["מבוטל", "בוטלה", "cancelled"])
def test_csv_cancelled_not_collected(svc, status):
    st, reason, collected = _csv_then(svc, status)
    assert st == "closed"
    assert reason == "cancelled" and collected == 0
