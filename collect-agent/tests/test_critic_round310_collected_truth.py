"""מבקר סבב 310 (גבי מנוע · גבי חיבורים): «נגבה» ו«שיעור החזר» — מקורות האמת לדיווח הכנסה.

`service.dashboard` → collected_agorot = סכום `amount_agorot` של **כל** חשבונית סגורה (₪), בלי סיבת סגירה.
נבדק [מאומת]:
  ✓ אימות 309 (מנהל 493): CSV ⇒ API — חשבונית שרק בקובץ לא נסגרת ולא נספרת. לא נשבר: סנכרון API רגיל שסוגר חשבונית
    ששולמה ⇒ «נגבה 1,200 ₪»; תאום CSV/API (3.6.4) = שרשור אחד. test_critic_round309 + test_critic_open_items ירוקים.
  ✓ ריקון אחרי 90 יום (ר-10) לא מוריד את «נגבה» (הסכום נשאר בשורה).
  🟡 Q · app/service.py → _ingest_rows (amount_agorot = היתרה הנוכחית) + dashboard: תשלום חלקי — חשבונית 1,200 ₪, היתרה
    במקור יורדת ל-500 ואז נסגרת ⇒ «נגבה 500 ₪» (לא 1,200), «שיעור החזר 29%» (במקום 50%). 700 ₪ ששולמו לא נספרים
    לעולם — וזה בדיוק מה שקורה בפריסת תשלומים.
  🟡 R · app/greeninvoice.py (מסמך שאינו STATUS_OPEN לא מוחזר) ⇒ sync סוגר ⇒ dashboard: חשבונית **שבוטלה** במקור
    (status 4 — זיכוי/ביטול, לא תשלום) נסגרת ונספרת «נגבה 1,200 ₪». גם ב-iCount `is_cancelled` ⇒ status 4 ⇒ אותו מסלול.
    צפוי: סיבת סגירה (שולם / בוטל / סומן ידנית) — ורק «שולם» נספר כהכנסה.
"""
from __future__ import annotations

import pytest


def _collected(svc):
    return svc.dashboard()["totals"]["collected_agorot"]


def test_regular_paid_counts_control(svc, fake_gi):
    svc.sync()
    fake_gi.docs[:] = [d for d in fake_gi.docs if d["id"] != "doc1"]
    svc.sync()
    assert _collected(svc) == 120000


@pytest.mark.xfail(strict=True, reason="סבב 310 Q: תשלום חלקי ⇒ «נגבה» סופר רק את היתרה האחרונה")
def test_partial_then_full_payment_counts_whole_amount(svc, fake_gi):
    svc.sync()
    fake_gi.docs[0]["amount"] = "500.00"
    svc.sync()
    fake_gi.docs[:] = [d for d in fake_gi.docs if d["id"] != "doc1"]
    svc.sync()
    assert _collected(svc) == 120000


@pytest.mark.xfail(strict=True, reason="סבב 310 R: חשבונית שבוטלה במקור נספרת «נגבה»")
def test_cancelled_in_source_is_not_collected(svc, fake_gi):
    svc.sync()
    fake_gi.docs[0]["status"] = 4
    svc.sync()
    assert _collected(svc) == 0
