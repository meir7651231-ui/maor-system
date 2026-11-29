"""מנהל 494 (מבקר 310🟡 Q): «נגבה» סופר את כל מה ששולם — גם תשלומים חלקיים בזמן שהחשבונית פתוחה.

לפני: amount_agorot = היתרה הנוכחית ⇒ 1,200 ⇒ 500 ⇒ שולם נספר «נגבה 500 ₪» (פריסת תשלומים בחסר).
עכשיו: paid_before_agorot צובר ירידות יתרה (שאינן זיכוי) באותו מטבע; «נגבה» = יתרה בסגירה + paid_before.
"""
from __future__ import annotations

from app.service import collected_of, partial_paid_delta


def _totals(svc):
    return svc.dashboard()["totals"]


def _close_doc1(svc, fake_gi):
    fake_gi.docs[:] = [d for d in fake_gi.docs if d["id"] != "doc1"]
    svc.sync()


def test_pure_delta():
    assert partial_paid_delta(120000, 0, 50000, 0) == 70000          # תשלום חלקי
    assert partial_paid_delta(120000, 0, 100000, 20000) == 0         # זיכוי — לא תשלום
    assert partial_paid_delta(120000, 0, 90000, 20000) == 10000      # זיכוי + תשלום באותו סנכרון
    assert partial_paid_delta(50000, 0, 120000, 0) == -70000         # קבלה בוטלה ⇒ מחזיר
    assert partial_paid_delta(50000, 0, 50000, 0) == 0
    assert collected_of({"amount_agorot": 500, "paid_before_agorot": 700}) == 1200
    assert collected_of({"amount_agorot": 500}) == 500                # שורה ישנה בלי העמודה
    assert collected_of({"amount_agorot": 500, "paid_before_agorot": None}) == 500


def test_three_installments_count_whole(svc, fake_gi):
    svc.sync()
    for left in ("800.00", "400.00"):
        fake_gi.docs[0]["amount"] = left
        svc.sync()
    _close_doc1(svc, fake_gi)
    t = _totals(svc)
    assert t["collected_agorot"] == 120000
    # שיעור ההחזר נגזר מאותו «נגבה»
    open_amt = sum(i["amount_agorot"] for i in svc.dashboard()["invoices"]
                   if i["status"] == "open" and (i.get("currency") or "ILS") == "ILS")
    assert t["recovery_rate_pct"] == round(100 * 120000 / (120000 + open_amt))


def test_open_partial_not_counted_until_closed(svc, fake_gi):
    """תשלום חלקי על חשבונית שעדיין פתוחה — לא «נגבה» (הגדרת «נגבה» = חשבוניות סגורות, ללא שינוי)."""
    svc.sync()
    fake_gi.docs[0]["amount"] = "500.00"
    svc.sync()
    assert _totals(svc)["collected_agorot"] == 0


def test_cancelled_receipt_rise_reverses(svc, fake_gi):
    """קבלה חלקית בוטלה במקור (היתרה חזרה ל-1,200) ⇒ התשלום החלקי לא נספר."""
    svc.sync()
    fake_gi.docs[0]["amount"] = "500.00"
    svc.sync()
    fake_gi.docs[0]["amount"] = "1200.00"
    svc.sync()
    _close_doc1(svc, fake_gi)
    assert _totals(svc)["collected_agorot"] == 120000


def test_correction_upward_never_negative(svc, fake_gi):
    """תיקון כלפי מעלה בלי תשלום קודם — paid_before לא יורד מתחת ל-0."""
    svc.sync()
    fake_gi.docs[0]["amount"] = "1500.00"
    svc.sync()
    row = svc.db.one("SELECT paid_before_agorot p FROM invoices WHERE external_id LIKE '%doc1'")
    assert row["p"] == 0
    _close_doc1(svc, fake_gi)
    assert _totals(svc)["collected_agorot"] == 150000


def test_currency_change_resets(svc, fake_gi):
    """מטבע השתנה במקור — הירידה אינה תשלום (אין השוואה בין מטבעות)."""
    svc.sync()
    fake_gi.docs[0]["amount"] = "500.00"
    svc.sync()
    fake_gi.docs[0]["currency"] = "USD"
    fake_gi.docs[0]["amount"] = "300.00"
    svc.sync()
    _close_doc1(svc, fake_gi)
    t = _totals(svc)
    assert t["collected_agorot"] == 0
    assert [(o["currency"], o["collected_agorot"]) for o in t["other_currency"]] == [("USD", 30000)]


def test_weekly_series_uses_full_amount(svc, fake_gi):
    svc.sync()
    fake_gi.docs[0]["amount"] = "500.00"
    svc.sync()
    _close_doc1(svc, fake_gi)
    series = svc.dashboard()["totals"].get("series") or svc.dashboard().get("series")
    assert sum(p["collected_agorot"] for p in series) == 120000
