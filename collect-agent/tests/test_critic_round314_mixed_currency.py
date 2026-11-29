"""מבקר סבב 314 (גבי מנוע): לקוח עם חשבוניות בשני מטבעות (₪ + $).

נבדק [מאומת]:
  ✓ אין רגרסיה מאז 42ce53c1 (מנהל 498 — «לא יכולה לשלם עד יום שני» = הבטחה); שומר ה-JS המוטמע (313) ירוק.
  ✓ תזכורת: רק על חשבונית ה-₪ (1001, «1,200 ₪»), בלי ערבוב מטבעות; ה-$ מתוזכרת אחרי שה-₪ נסגרת.
  ✓ «נגבה»: תשלום חלקי ב-$ (300 ⇒ 100 ⇒ נסגרה) נספר במלואו ב-other_currency ($300), בנפרד מה-₪.
  ✓ פעולות לבעלים בעסק CSV («לשלוח העתק…») עוברות את מילון המקור ב-inbox («ממערכת החשבוניות שלכם»).
  🟡 V · app/conversation.py → _decide (HOW_TO_PAY, ~4437): «איך משלמים?» ⇒ «אפשר לשלם (1,200 ₪ + $300) בקישור המאובטח:
    …/pay/studio?invoice=1001» — קישור **אחד**, של חשבונית ה-₪ בלבד, מוצג כמשלם את שני הסכומים. לקוחה ששילמה בקישור
    חושבת שסגרה גם את ה-$300, והתזכורות על ה-$ ימשיכו. צפוי: במטבע מעורב — לפרט לכל חשבונית (מספר + סכום + קישור משלה),
    או לנקוב רק בסכום שהקישור באמת גובה.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from app.conversation import OpenInvoice, respond
from evals.harness import build_ctx

MIXED = (OpenInvoice("1001", 120000, "ILS"), OpenInvoice("1007", 30000, "USD"))


def _how_to_pay(invoices):
    return respond("איך אפשר לשלם?", replace(build_ctx({}), invoices=invoices)).reply


def test_single_currency_link_control():
    r = _how_to_pay((OpenInvoice("1001", 120000, "ILS"),))
    assert "1,200 ₪" in r and "https://" in r


@pytest.mark.xfail(strict=True, reason="סבב 314 V: ₪+$ ⇒ «(1,200 ₪ + $300) בקישור» אחד שגובה רק את ה-₪")
def test_mixed_currency_link_does_not_claim_both():
    r = _how_to_pay(MIXED)
    one_link = r.count("https://") == 1
    assert not (one_link and "$300" in r and "1,200 ₪" in r)
