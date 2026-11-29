"""מבקר סבב 309 (גבי חיבורים · גבי מנוע): הכיוון ההפוך — CSV ⇒ חשבונית ירוקה (API).

נבדק [מאומת]:
  ✓ אימות 308 (מנהל 492): API ⇒ CSV — החשבוניות הפתוחות עוברות לבעלות הקובץ (`csv:{מספר}`, adopted_from), שורה
    בקובץ מאשרת/סוגרת אותן, ותזכורת עליהן חוזרת לאישור עם סיבה `csv_from_previous_source` (לא «ננסה שוב» לתמיד).
    וגם 491: «שולם» ישירות מכרטיס «טוען/ת ששילם/ה». test_critic_round308 9/9.
  ✓ CSV ⇒ API: חשבונית שקיימת בשניהם (1001) — מאומצת לשרשור אחד (critic 3.6.4 לא נשבר), התזכורת המאושרת נשמרת.
  🟠 P · app/service.py → sync (full=True) / _switch_source: חשבונית שקיימת **רק בקובץ** (9999 — חוב ישן מלפני המעבר,
    או מערכת אחרת) נסגרת בסנכרון המלא הראשון אחרי המעבר, כאילו שולמה: «נגבה 700 ₪», «שיעור החזר 23%», והתזכורת
    המאושרת עליה מבוטלת בשקט (invoice_closed). אותו דפוס בדיוק של critic 3.6.4 («סנכרון API מלא סגר את עותק ה-CSV
    ⇒ נספר כנגבה»), בכיוון ההפוך. צפוי: חשבונית CSV שה-API לא מכיר ⇒ נשארת פתוחה/לבדיקה («לא נמצאה במקור החדש»), לא
    «נגבה»; ובוודאי לא נספרת בהכנסות.
"""
from __future__ import annotations

import pytest

H = "מספר חשבונית,שם לקוח,טלפון,סכום,תאריך לתשלום\n"


def _csv_then_api(svc):
    object.__setattr__(svc.s, "source_system", "csv")
    svc._switch_source("csv")
    svc.import_csv((H + "1001,דנה כהן,050-1234567,1200,2026-10-01\n9999,רון לוי,052-1111111,700,2026-10-05\n").encode())
    svc.confirm_open_list([x["id"] for x in svc.open_list()["pending"]], [])
    svc.plan()
    for x in svc.db.q("SELECT id FROM reminders"):
        svc.approve(x["id"], confirm_open=True)
    svc.update_design_settings({"source": {"system": "greeninvoice"}}, "owner", True)
    svc.sync()


def test_twin_adopted_single_thread_control(svc):
    _csv_then_api(svc)
    rows = svc.db.q("SELECT external_id, status FROM invoices WHERE number='1001'")
    assert [(r["external_id"], r["status"]) for r in rows] == [("doc1", "open")]


@pytest.mark.xfail(strict=True, reason="סבב 309 P: חשבונית CSV שה-API לא מכיר נסגרת במעבר ונספרת «נגבה»")
def test_csv_only_invoice_not_counted_collected_after_switch(svc):
    _csv_then_api(svc)
    assert svc.dashboard()["totals"]["collected_agorot"] == 0
    assert svc.db.one("SELECT status FROM invoices WHERE number='9999'")["status"] == "open"
