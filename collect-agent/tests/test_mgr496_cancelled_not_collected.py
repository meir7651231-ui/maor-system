"""מנהל 496 (מבקר 310🟡 R): חשבונית שבוטלה במקור לא נספרת «נגבה».

לפני: חיפוש הפתוחות לא מבחין בין «שולם» ל«בוטל» ⇒ מסמך שבוטל (GI status 3/4, iCount is_cancelled) נעלם מהסנכרון,
נסגר, ונספר בהכנסה («נגבה», «שיעור החזר», גרף 8 השבועות, beta_metrics).
עכשיו: על כל נעלמת שואלים את המקור (`get_document`); 3/4 ⇒ `close_reason='cancelled'` ⇒ 0 ב«נגבה». כשל/404 ⇒
«לא ידוע» ⇒ נסגרת ונספרת כמו קודם. נפתחה מחדש ⇒ הסיבה מתנקה. גם הרענון שלפני שליחה ו-refresh_customer מסמנים.
"""
from __future__ import annotations

from app.beta_metrics import beta_metrics
from app.integrations.icount import map_icount_doc
from app.service import collected_of, is_cancelled_close

DANA = 1


def _row(svc, doc="doc1"):
    return svc.db.one("SELECT * FROM invoices WHERE external_id LIKE ?", (f"%{doc}",))


def _totals(svc):
    return svc.dashboard()["totals"]


def test_pure_helpers():
    assert collected_of({"amount_agorot": 500, "paid_before_agorot": 700, "close_reason": "cancelled"}) == 0
    assert collected_of({"amount_agorot": 500, "paid_before_agorot": 0, "close_reason": None}) == 500
    assert collected_of({"amount_agorot": 500}) == 500      # שורה ישנה בלי העמודה ⇒ ביט-זהה
    assert is_cancelled_close({"close_reason": "cancelled"})
    assert not is_cancelled_close({"amount_agorot": 1})


def test_cancelled_gi_status4_not_collected_anywhere(svc, fake_gi):
    svc.sync()
    fake_gi.docs[0]["status"] = 4
    svc.sync()
    row = _row(svc)
    assert row["status"] == "closed" and row["close_reason"] == "cancelled"
    t = _totals(svc)
    assert t["collected_agorot"] == 0
    series = t.get("series") or svc.dashboard().get("series")
    assert sum(p["collected_agorot"] for p in series) == 0 and sum(p["count"] for p in series) == 0
    assert beta_metrics(svc.db)["closed_after_reminder_ils_agorot"] == 0
    # התזכורות עליה בוטלו כרגיל (סגירה = סגירה, רק לא הכנסה)
    assert not svc.db.one("SELECT 1 FROM reminders WHERE invoice_id=? AND status IN ('planned','approved',"
                          "'pending_approval')", (row["id"],))


def test_status3_cancelling_also_excluded(svc, fake_gi):
    svc.sync()
    fake_gi.docs[0]["status"] = 3
    svc.sync()
    assert _row(svc)["close_reason"] == "cancelled" and _totals(svc)["collected_agorot"] == 0


def test_paid_in_source_still_counted(svc, fake_gi):
    """בקרה: נסגרה במקור כשולמה (status 1) ⇒ «נגבה» כמו קודם."""
    svc.sync()
    fake_gi.docs[0]["status"] = 1
    svc.sync()
    assert _row(svc)["close_reason"] is None
    assert _totals(svc)["collected_agorot"] == 120000


def test_lookup_failure_counts_as_before(svc, fake_gi):
    """רענון המסמך נכשל (500) ⇒ «לא ידוע» ⇒ נסגרת (לא חוסמים סגירה בגלל תקלה). מבקר 580: אבל **לא** נספרת
    «נגבה» — close_reason='unverified', כמו נעלמת מעבר לתקרת הבדיקה."""
    svc.sync()
    fake_gi.docs[0]["status"] = 4
    fake_gi.fail_refresh = True
    svc.sync()
    row = _row(svc)
    assert row["status"] == "closed" and row["close_reason"] == "unverified"
    assert _totals(svc)["collected_agorot"] == 0


def test_reopen_clears_reason(svc, fake_gi):
    svc.sync()
    fake_gi.docs[0]["status"] = 4
    svc.sync()
    fake_gi.docs[0]["status"] = 0          # הביטול בוטל — המסמך פתוח שוב
    svc.sync()
    row = _row(svc)
    assert row["status"] == "open" and row["close_reason"] is None
    fake_gi.docs[:] = [d for d in fake_gi.docs if d["id"] != "doc1"]   # ועכשיו שולם ונעלם
    svc.sync()
    assert _totals(svc)["collected_agorot"] == 120000


def test_refresh_before_send_marks_cancelled(svc, fake_gi):
    svc.sync()
    iid = _row(svc)["id"]
    fake_gi.docs[0]["status"] = 4          # בוטל במקור בין התכנון לשליחה
    assert svc._refresh_invoice(None, svc._invoice(iid)) == "closed"
    assert _row(svc)["close_reason"] == "cancelled"
    assert _totals(svc)["collected_agorot"] == 0


def test_refresh_customer_marks_cancelled(svc, fake_gi):
    svc.sync()
    fake_gi.docs[0]["status"] = 4
    svc.refresh_customer(DANA)
    row = _row(svc)
    assert row["status"] == "closed" and row["close_reason"] == "cancelled"


def test_icount_is_cancelled_maps_to_4():
    d = {"doctype": "invoice", "docnum": "7", "status": 1, "is_cancelled": True, "total": "100",
         "client_name": "x", "dateissued": "2026-09-01"}
    assert map_icount_doc(d).status == 4
