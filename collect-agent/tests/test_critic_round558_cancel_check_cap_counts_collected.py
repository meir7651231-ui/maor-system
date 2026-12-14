"""מבקר סבב 558 (🟡, גבי חיבורים): מעל 50 חשבוניות שבוטלו במקור בסנכרון אחד — העודפות נספרות «נגבה» בשקט ולתמיד.

[מאומת] מנהל 496 (מבקר 310 R): נעלמת מהסנכרון ⇒ `_cancelled_at_source` שואל את המקור (`get_document`), 3/4 ⇒
`close_reason='cancelled'` ⇒ 0 ב«נגבה». אבל הבדיקה חתוכה ל-`CANCEL_CHECK_MAX=50` (`gone[:50]`) — וכל השאר נסגרות עם
close_reason=None, כלומר «שולמו». אין רישום ביומן שחלק לא נבדק, אין כרטיס, ואין בדיקה חוזרת בסנכרון הבא (הן כבר
סגורות, לא ב-gone) ⇒ הטעות קבועה. סף ההיעלמות ההמונית לא מגן: 55 מתוך 120 (פחות מחצי) ⇒ סגירה רגילה.
תרחיש: 120 פתוחות, ניקוי סוף-שנה במקור מבטל 55 ⇒ סנכרון ⇒ 50 cancelled, 5 None ⇒ collected_agorot=600000
(6,000 ₪ הכנסה שלא הייתה).
מצופה: כל מבוטלת במקור ⇒ cancelled (בדיקה מלאה/ממשיכה בסנכרון הבא), או לפחות סימון «לא נבדק» שלא נספר כנגבה.
✓ נבדק בלי ממצא: עד 50 מבוטלות ⇒ כולן cancelled ו-0 ב«נגבה»; היעלמות של מחצית ומעלה ⇒ נעצרת (mass_vanish).
רכיב: app/service.py → `_cancelled_at_source` (`gone[: self.CANCEL_CHECK_MAX]`) ; לולאת הסגירה ב-`_ingest_rows`.
"""
from __future__ import annotations

from tests.conftest import gi_doc


def _cancel(svc, fake_gi, n):
    fake_gi.docs[:] = [gi_doc(i, phone=f"050-{1000000 + i}", name=f"לקוח {i}") for i in range(1, 121)]
    fake_gi.page_size = 500
    svc.sync()
    for d in fake_gi.docs[:n]:
        d["status"] = 4
    out = svc.sync()
    rows = svc.db.q("SELECT close_reason FROM invoices WHERE status='closed'")
    return out, [r["close_reason"] for r in rows], svc.dashboard()["totals"]["collected_agorot"]


def test_control_up_to_cap_all_cancelled(svc, fake_gi):
    out, reasons, collected = _cancel(svc, fake_gi, 50)
    assert out["closed"] == 50 and reasons == ["cancelled"] * 50 and collected == 0


def test_over_cap_cancelled_not_collected(svc, fake_gi):
    out, reasons, collected = _cancel(svc, fake_gi, 55)
    assert out["closed"] == 55
    assert reasons.count("cancelled") == 55 and collected == 0


def test_beyond_cap_unverified_not_collected(svc, fake_gi, monkeypatch):
    """גבי backend (14.12): מעבר לתקרה ⇒ close_reason='unverified' — נסגרת אבל לא «נגבה»."""
    monkeypatch.setattr(type(svc), "CANCEL_CHECK_MAX", 10)
    out, reasons, collected = _cancel(svc, fake_gi, 15)
    assert out["closed"] == 15 and sorted(reasons) == ["cancelled"] * 10 + ["unverified"] * 5 and collected == 0
