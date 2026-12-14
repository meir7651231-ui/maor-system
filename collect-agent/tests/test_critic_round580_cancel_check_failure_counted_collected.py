"""מבקר סבב 580 · CCCCCCCCCCCCC 🟡 (גבי חיבורים) — תקיפת תיקון 558: בדיקת ביטול שנכשלה (רשת/404) ⇒ «נגבה» לתמיד.

תיקון 558 (0dc9cd3e) קבע: נעלמת שלא נבדקה מול המקור (מעבר ל-`CANCEL_CHECK_MAX`) ⇒ close_reason='unverified' ⇒ לא
נספרת «נגבה». אבל ב-`_cancelled_at_source` נעלמת **בתוך** התקרה שהבדיקה שלה נכשלה (`get_document` זורק — timeout,
5xx, 404) מקבלת `doc = None` ⇒ לא ב-cancelled, לא ב-still_open, **לא ב-unverified** ⇒ close_reason=None ⇒ «שולמה».
כלומר: «לא נבדקה בגלל התקרה» לא נספרת, «לא נבדקה בגלל תקלה» נספרת. בדיוק אותה אי-ודאות — ובסנכרון הבא החשבונית
כבר סגורה (לא ב-gone) ⇒ אין בדיקה חוזרת ⇒ חשבונית שבוטלה במקור נשארת הכנסה של 1,200 ₪ ב«נגבה» לתמיד.
ביקורת: אותה מבוטלת כשהבדיקה מצליחה ⇒ cancelled, 0 ב«נגבה».
רכיב: app/service.py → `_cancelled_at_source` (`except Exception: doc = None` בלי `unverified.add(iid)`).
"""
from __future__ import annotations

import pytest

from tests.conftest import gi_doc


def _cancel_one(svc, fake_gi, monkeypatch, fail):
    fake_gi.docs[:] = [gi_doc(i, phone=f"050-{1000000 + i}", name=f"לקוח {i}") for i in range(1, 11)]
    fake_gi.page_size = 500
    svc.sync()
    fake_gi.docs[0]["status"] = 4          # בוטלה במקור ⇒ נעלמת מחיפוש הפתוחות
    if fail:
        def boom(*a, **k):
            raise TimeoutError("read timeout")
        monkeypatch.setattr(svc.gi, "get_document", boom)
    out = svc.sync()
    rows = svc.db.q("SELECT close_reason FROM invoices WHERE status='closed'")
    return out["closed"], [r["close_reason"] for r in rows], svc.dashboard()["totals"]["collected_agorot"]


def test_control_check_succeeds_cancelled(svc, fake_gi, monkeypatch):
    assert _cancel_one(svc, fake_gi, monkeypatch, fail=False) == (1, ["cancelled"], 0)


@pytest.mark.xfail(strict=True, reason="CCCCCCCCCCCCC: כשל get_document ⇒ close_reason=None ⇒ «נגבה» (לא unverified)")
def test_check_failure_not_counted_collected(svc, fake_gi, monkeypatch):
    closed, reasons, collected = _cancel_one(svc, fake_gi, monkeypatch, fail=True)
    assert closed == 1   # נסגרת (לא חוסמים סגירה בגלל תקלה) — רק לא נספרת
    assert reasons[0] in ("cancelled", "unverified") and collected == 0, (reasons, collected)
