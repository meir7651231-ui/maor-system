"""מבקר סבב 579 · BBBBBBBBBBBBB 🟡 (גבי חיבורים) — תקיפת תיקון 557: «מבוטל» עם אפס מוביל שונה נספר «נגבה».

תיקון 557 (e16b6a4f) הוסיף `CsvResult.cancelled` ו-`_csv_close_paid` כותב close_reason='cancelled' רק כש-`num in
res.cancelled`. אבל `_csv_leading_zero_aliases` (מנהל 743) ממפה לפני הסגירה מספר-בקובץ למספר הקיים במאגר ומשכתב
**רק** את `res.invoices` / `res.credits` / `res.closed` — לא את `res.cancelled`. חשבונית «0123» פתוחה ⇒ קובץ הבא
מייצא «123» בסטטוס «מבוטל» ⇒ closed=['0123'] אבל cancelled=['123'] ⇒ close_reason=None ⇒ «נגבה» 1,200 ₪ —
בדיוק 557, דרך המסלול של מספר עם/בלי אפס מוביל (שכיח: Excel מוריד אפסים מובילים).
ביקורת: אותו מספר בדיוק («0123» ⇒ «0123 מבוטל») ⇒ cancelled, 0 ב«נגבה» (התיקון עובד).
רכיב: app/service.py → `_csv_leading_zero_aliases` (`res.closed[:] = …` בלי `res.cancelled`).
"""
from __future__ import annotations

import pytest

H = "מספר חשבונית,שם לקוח,טלפון,סכום,תאריך לתשלום,סטטוס\n"


def _csv_then(svc, first, second):
    object.__setattr__(svc.s, "source_system", "csv")
    svc._switch_source("csv")
    svc.import_csv((H + f"{first},דנה כהן,050-1234567,1200,2026-10-01,פתוח\n").encode())
    svc.confirm_open_list([x["id"] for x in svc.open_list()["pending"]], [])
    svc.import_csv((H + f"{second},דנה כהן,050-1234567,1200,2026-10-01,מבוטל\n").encode())
    row = svc.db.one("SELECT status, close_reason FROM invoices WHERE number=?", (first,))
    return row["status"], row["close_reason"], svc.dashboard()["totals"]["collected_agorot"]


def test_control_same_number_cancelled_not_collected(svc):
    assert _csv_then(svc, "0123", "0123") == ("closed", "cancelled", 0)


@pytest.mark.xfail(strict=True, reason="BBBBBBBBBBBBB: alias אפס-מוביל לא משכתב res.cancelled ⇒ «נגבה»")
def test_leading_zero_alias_cancelled_not_collected(svc):
    st, reason, collected = _csv_then(svc, "0123", "123")
    assert st == "closed"   # הכינוי עבד — החשבונית הקיימת נסגרה
    assert (reason, collected) == ("cancelled", 0), (reason, collected)
