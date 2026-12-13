"""מבקר סבב 562 (🟡, גבי חיבורים): אחרי מעבר API ⇒ CSV, שורת זיכוי בקובץ של דנה «לא משויכת לשום לקוח» — דנה לא מושהית.

[מאומת] 2.16: שורת CSV שלילית (זיכוי) ⇒ review ⇒ `_hold_for_credit_review` משהה את הלקוח (credit_review) כדי לא
לדרוש סכום שגוי. אחרי מעבר מ-API, הלקוחות שמורים במזהה ה-API (`cl1`); חשבונית 1001 מהקובץ מצטרפת אליהם דרך
`_api_customer_for_csv` (בתוך `_customer_key_db`, רק ל-`csv:`). אבל שורת הזיכוי ממופה ב-`customer_key(doc)` הגולמי
(`phone:9725…`) ⇒ אין לקוח כזה ⇒ `_orphan_credit_alert`: «זיכוי שלא הצלחנו לשייך לשום לקוח (אין מזהה, מייל או טלפון
תואמים)» — כשהטלפון והשם זהים בדיוק לדנה שבאותו קובץ. דנה לא מושהית ⇒ תזכורת על מלוא 1,200 ₪ למרות זיכוי 500.
מצופה: הזיכוי משויך כמו החשבונית שבאותו קובץ ⇒ דנה מושהית (credit_review), בלי כרטיס orphan כוזב.
✓ נבדק בלי ממצא: עסק CSV מלידה (בלי API קודם) ⇒ אותה שורת זיכוי ⇒ דנה מושהית.
רכיב: app/service.py → `_hold_for_credit_review` (`customer_key(doc)` בלי `_api_customer_for_csv`) ;
`_orphan_credit_alert` (נוסח «אין טלפון תואם» כשיש).
"""
from __future__ import annotations

import pytest

H = "מספר חשבונית,שם לקוח,טלפון,סכום,תאריך לתשלום,סטטוס\n"
ROWS = "1001,דנה כהן,050-1234567,1200,2026-10-01,פתוח\n9001,דנה כהן,050-1234567,-500,2026-11-01,פתוח\n"


def _import(svc):
    object.__setattr__(svc.s, "source_system", "csv")
    svc._switch_source("csv")
    out = svc.import_csv((H + ROWS).encode())
    dana = svc.db.one("SELECT c.paused_reason FROM customers c JOIN invoices i ON i.customer_id=c.id "
                      "WHERE i.number='1001'")
    orphan = svc.db.one("SELECT 1 FROM messages WHERE message_id LIKE 'credit:orphan:%'")
    return out["credits"], dana["paused_reason"], bool(orphan)


def test_control_csv_from_birth_holds_dana(svc):
    assert _import(svc) == (1, "credit_review", False)


@pytest.mark.xfail(strict=True, reason="LLLLLLLLLLLL: זיכוי CSV של לקוח API ⇒ orphan כוזב, אין השהיה")
def test_csv_credit_after_api_holds_dana(svc):
    svc.sync()   # דנה נשמרת כ-cl1 מה-API
    assert _import(svc) == (1, "credit_review", False)
