"""מבקר סבב 519 · SSSSSSSSSS — עמוד החייב /p אחרי תשלום חלקי של תזכורת מאוחדת מציג את החשבונית ששולמה כחוב.

תזכורת מאוחדת (1001 על 1,200 ₪ + 1005 על 300 ₪) נשלחה עם הקישור /p/<קוד של 1001>. הלקוחה שילמה את 1001 (נסגרה),
1005 עדיין פתוחה. היא פותחת את הקישור:
  · `service.landing`: `_landing_items` מחזיר רק את 1005 (count=1) ⇒ `open=True`, אבל `number`/`amount`/`due` נלקחים
    מ-`inv` של הקוד — **1001 שנסגרה**.
  · `main.landing_page`: פריט אחד ⇒ ענף «חשבונית בודדת» ⇒ «חשבונית 1001 · מועד 01.10.2026 · 1,200 ₪», בלי קישור
    תשלום, עם «כבר שילמתי» ו«בקשת פריסה» — דרישה של 1,200 ₪ ששולמו, ו-1005 (300 ₪ שבאמת פתוחים) לא מופיעה בכלל.

מצופה: כשחשבונית הקוד סגורה והפריט היחיד שנותר הוא חשבונית אחרת — העמוד מציג את החשבונית הפתוחה בפועל (מספר וסכום
שלה), ולא מציג את 1001/1,200 ₪ כחוב.
"""
from __future__ import annotations

import re

import pytest

from app.main import landing_page


@pytest.mark.xfail(strict=True, reason="SSSSSSSSSS: /p מציג חשבונית ששולמה (1001, 1,200 ₪) כחוב פתוח")
def test_landing_after_partial_merged_payment_shows_the_open_invoice(svc, fake_gi):
    from tests.conftest import gi_doc
    fake_gi.docs.append(gi_doc(5, client_id="cl1", amount="300.00", due="2026-10-15"))
    svc.sync()
    paid = svc.db.one("SELECT * FROM invoices WHERE external_id='doc1'")
    still = svc.db.one("SELECT * FROM invoices WHERE external_id='doc5'")
    assert paid["amount_agorot"] == 120000 and still["amount_agorot"] == 30000
    rid = svc.db.x("INSERT INTO reminders(invoice_id,step,template_key,scheduled_for,status,requires_approval,"
                   "body,payload) VALUES(?,0,'friendly','2026-11-08T10:00:00','sent_dry_run',1,'','[]')",
                   (paid["id"],))
    for iid in (paid["id"], still["id"]):
        svc.db.x("INSERT OR IGNORE INTO reminder_invoices(reminder_id,invoice_id) VALUES(?,?)", (rid, iid))
    code = svc._short_code(paid)                       # הקישור שבהודעה המאוחדת
    svc.db.x("UPDATE invoices SET status='paid' WHERE id=?", (paid["id"],))   # הלקוחה שילמה את 1001

    info = svc.landing(code)
    assert info["open"] and info["count"] == 1        # 1005 עדיין פתוחה
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", landing_page(info)))
    assert "1,200" not in text, text[:300]            # לא דורשים את מה ששולם
    assert "1005" in text and "300" in text, text[:300]
