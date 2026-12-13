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

import pytest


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


@pytest.mark.xfail(strict=True, reason="JJJJJJJJJJJJ: זיכוי מלא ⇒ נסגרת כשולמה ⇒ נספרת «נגבה»")
def test_full_credit_not_collected(svc, fake_gi):
    status, _, collected = _credit(svc, fake_gi, "1200.00")
    assert status == "closed"
    assert collected == 0
