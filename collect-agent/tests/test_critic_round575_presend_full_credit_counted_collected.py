"""מבקר סבב 575 · XXXXXXXXXXXX 🟡 «גבי חיבורים» — תקיפת התיקון של JJJJJJJJJJJJ (560): זיכוי מלא ברענון לפני שליחה.

התיקון (0dc9cd3e) סוגר חוב שזוכה במלואו כ-`cancelled` — אבל רק בסנכרון (`Netting.credited` ⇒ `_credited_full`).
ברענון שלפני שליחה (`_fresh_doc` ⇒ `amount - credit ≤ 0`) הסגירה ב-`_refresh_invoice`/`refresh_customer` קובעת
`close_reason = "cancelled" if doc.status in CANCELLED_STATUSES else None` — הזיכוי לא משנה את `status` של המסמך ⇒
`None` ⇒ «נגבה». iCount invoice-3001 (1,500): סנכרון ⇒ אישור תזכורת ⇒ זיכוי מלא 1,500 ⇒ dispatch ⇒ החשבונית נסגרת
`close_reason=None`, ולוח הבקרה מציג 1,500 ₪ «נגבה» — בדיוק מה ש-560 תיקן, דרך הדלת השנייה. אותו זיכוי שנראה
בסנכרון ⇒ `cancelled` ⇒ 0 «נגבה».

רכיב: app/service.py → `_refresh_invoice` / `refresh_customer` (`why = "cancelled" if … doc.status in
CANCELLED_STATUSES else None`) מול `_fresh_doc` (מחסר זיכויים). תיקון מוצע: `_fresh_doc` מסמן שהיתרה התאפסה בגלל
זיכוי ⇒ close_reason='cancelled' (כמו בסנכרון).
"""
import pytest

from tests.test_credit_all_sources import _icount, _reminder_for

INV = "icount:invoice-3001"


def _closed(svc):
    return svc.db.one("SELECT status, close_reason FROM invoices WHERE external_id=?", (INV,))


def test_control_full_credit_seen_at_sync_is_cancelled(clock):
    svc, m = _icount(clock)
    svc.sync()
    m.credit("invoice", 3001, 1500)
    svc.sync()
    assert tuple(_closed(svc)) == ("closed", "cancelled")
    assert svc.dashboard()["totals"]["collected_agorot"] == 0


@pytest.mark.xfail(strict=True, reason="XXXXXXXXXXXX: זיכוי מלא ברענון לפני שליחה ⇒ close_reason None ⇒ «נגבה» 1,500")
def test_full_credit_seen_before_send_not_collected(clock):
    svc, m = _icount(clock)
    svc.sync()
    rid = _reminder_for(svc, INV)
    svc.approve(rid)
    m.credit("invoice", 3001, 1500)
    svc.dispatch()
    assert svc._reminder(rid)["status"] == "cancelled"
    assert tuple(_closed(svc)) == ("closed", "cancelled")
    assert svc.dashboard()["totals"]["collected_agorot"] == 0
