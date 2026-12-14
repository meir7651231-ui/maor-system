"""מבקר סבב 560 (🟡, גבי חיבורים): חשבונית שזוכתה במלואה (מסמך זיכוי 330) נסגרת כ«שולמה» ⇒ «נגבה» מנופח.

[מאומת] 2.16: `net_credits` מקזז זיכוי שמצביע על חוב פתוח אחד; יתרה ≤0 ⇒ החוב יוצא מהרשימה. ב-`_ingest_rows`
הוא כבר לא ב-`seen` ⇒ נכנס ל-`gone` ⇒ נסגר עם close_reason=None ו-amount_agorot=120000 שנשאר מהסנכרון הקודם.
`collected_of` סופר אותו ⇒ «נגבה» 1,200 ₪, שיעור החזר 50% — על חוב שבעל העסק **ביטל בזיכוי**, לא גבה.
זה בדיוק R של 310 (מנהל 496: בוטלה ⇒ לא נגבה) במסלול הזיכוי: get_document על החשבונית עצמה מחזיר status=0,
ולכן `_cancelled_at_source` לא מסמן.
מצופה: חוב שיצא בגלל זיכוי מלא ⇒ close_reason שאינו נספר («זוכה»/cancelled) ⇒ 0 ב«נגבה».
✓ נבדק בלי ממצא: זיכוי חלקי (500 מ-1,200) ⇒ נשאר פתוח ביתרה 700, 0 ב«נגבה».
רכיב: app/greeninvoice.py → `net_credits` (מסיר חוב שזוכה במלואו בלי סימון) ; app/service.py → `_ingest_rows`
(לולאת הסגירה על `gone`) / `collected_of`.
"""
from __future__ import annotations


def _credit(svc, fake_gi, amount):
    svc.sync()
    fake_gi.docs.append({"id": "cr1", "number": "9001", "type": 330, "status": 0, "amount": amount,
                         "currency": "ILS", "documentDate": "2026-11-08", "linkedDocumentIds": ["doc1"],
                         "client": {"id": "cl1", "name": "דנה כהן", "phone": "050-1234567"}})
    svc.sync()
    row = svc.db.one("SELECT status, amount_agorot FROM invoices WHERE external_id LIKE '%doc1'")
    return row["status"], row["amount_agorot"], svc.dashboard()["totals"]["collected_agorot"]


def test_control_partial_credit_stays_open(svc, fake_gi):
    assert _credit(svc, fake_gi, "500.00") == ("open", 70000, 0)


def test_full_credit_not_collected(svc, fake_gi):
    status, _, collected = _credit(svc, fake_gi, "1200.00")
    assert status == "closed"
    assert collected == 0


def test_netting_reports_fully_credited():
    """גבי backend (14.12): net_credits מדווח חוב שזוכה במלואו (credited), חלקי — לא."""
    from datetime import date

    from app.greeninvoice import Invoice, net_credits
    d = Invoice(external_id="d1", number="1", doc_type=305, amount_agorot=120000, currency="ILS",
                issued=date(2026, 11, 1), due=None, client_external_id="c", client_name="x", client_phone="",
                client_email="", status=0)
    c = Invoice(external_id="c1", number="9", doc_type=330, amount_agorot=120000, currency="ILS",
                issued=date(2026, 11, 2), due=None, client_external_id="c", client_name="x", client_phone="",
                client_email="", status=0, linked_ids=("d1",))
    net = net_credits([d], [c])
    assert net.invoices == [] and net.credited == ["d1"]
    assert net_credits([d], [c.__class__(**{**c.__dict__, "amount_agorot": 50000})]).credited == []
