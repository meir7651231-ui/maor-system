"""מנהל 656 · מבקר 425 JJJJJJJ 🔴 — השורש: `iter_open_invoices` לא סינן לפי סוג מסמך.

חיפוש החוב הפתוח (type=[300,305]) שהחזיר גם זיכוי 330 (או קבלה/320) ⇒ הזיכוי נקלט כ«חוב פתוח» ⇒
יתרת הלקוחה = 700 (נטו) + 500 (הזיכוי עצמו) = 1,200 — בדיוק הסכום הישן שבטיוטה ⇒ בדיקת-הסכום
שלפני השליחה «עברה» ו«אפשר לשלם (1,200 ₪)» יצא על יתרה 700; וגם תזכורת תשלום על הזיכוי עצמו.
עכשיו: סינון כפול בצד שלנו (כמו `_iter_docs`) — רק 300/305 הם חוב.
"""
from __future__ import annotations

import httpx

from app.greeninvoice import GreenInvoiceClient


def _doc(i, typ, amount="100.00"):
    return {"id": f"d{i}", "number": str(i), "type": typ, "status": 0, "amount": amount,
            "amountDueVat": amount, "currency": "ILS", "documentDate": "2026-11-01",
            "client": {"id": "c1", "name": "דנה", "phone": "050-1234567"}}


def _client(items):
    def handler(req: httpx.Request) -> httpx.Response:
        if req.url.path.endswith("/account/token"):
            return httpx.Response(200, json={"token": "t", "expires": 9999999999})
        # שרת שמתעלם מפילטר הסוג
        return httpx.Response(200, json={"items": items, "page": 1, "pages": 1,
                                         "total": len(items), "pageSize": 50})
    return GreenInvoiceClient("https://sandbox.example/api/v1", "k", "s", transport=httpx.MockTransport(handler))


def test_non_debt_types_not_open_debts():
    gi = _client([_doc(1, 305), _doc(2, 300), _doc(3, 330), _doc(4, 400), _doc(5, 320)])
    got = sorted(i.external_id for i in gi.iter_open_invoices())
    assert got == ["d1", "d2"]


def test_credit_note_never_reminded(svc, fake_gi, clock):
    fake_gi.docs.append({"id": "cr9", "number": "9009", "type": 330, "status": 0, "amount": "300.00",
                         "currency": "ILS", "documentDate": "2026-11-08", "linkedDocumentIds": [],
                         "client": {"id": "cl9", "name": "רון לוי", "phone": "052-7654321"}})
    svc.sync()
    assert svc.db.one("SELECT 1 FROM invoices WHERE external_id='cr9' AND status='open'") is None


def test_source_guard():
    import inspect

    from app import greeninvoice
    src = inspect.getsource(greeninvoice.GreenInvoiceClient.iter_open_invoices)
    assert "doc_type in OPEN_DEBT_TYPES" in src
