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

from app.conversation import Escalation, OpenInvoice, respond
from evals.harness import build_ctx

MIXED = (OpenInvoice("1001", 120000, "ILS"), OpenInvoice("1007", 30000, "USD"))


def _how_to_pay(invoices):
    return respond("איך אפשר לשלם?", replace(build_ctx({}), invoices=invoices)).reply


def test_single_currency_link_control():
    r = _how_to_pay((OpenInvoice("1001", 120000, "ILS"),))
    assert "1,200 ₪" in r and "https://" in r


def test_mixed_currency_link_does_not_claim_both():
    r = _how_to_pay(MIXED)
    # מנהל 499: שני הסכומים מותר שיופיעו — אסור שיוצגו כמשולמים יחד בקישור האחד
    one_link = r.count("https://") == 1
    assert not (one_link and "1,200 ₪ + $300" in r)
    assert "על $300 נשלח לכם פרטי תשלום בנפרד" in r


# מנהל 499 (תיקון V): נוקבים רק בסכום שהקישור גובה; על המטבע האחר — «נשלח פרטים בנפרד» + כרטיס לבעלים.
@pytest.mark.parametrize("channel", ["sms", "email"])
def test_mixed_names_only_link_currency(channel):
    d = respond("איך אפשר לשלם?", replace(build_ctx({}), invoices=MIXED, channel=channel))
    assert d.reply.count("https://") == 1
    assert "את 1,200 ₪ בקישור" in d.reply
    assert "על $300 נשלח לכם פרטי תשלום בנפרד" in d.reply
    assert "1,200 ₪ + $300" not in d.reply
    assert d.escalate == Escalation.NORMAL and not d.auto_send
    assert "mixed_currency" in d.tags
    assert any("$300" in a for a in d.owner_actions)


def test_mixed_link_currency_follows_first_invoice():
    invs = (OpenInvoice("1007", 30000, "USD"), OpenInvoice("1001", 120000, "ILS"), OpenInvoice("1002", 5000, "ILS"))
    r = _how_to_pay(invs)
    assert "את $300 בקישור" in r and "על 1,250 ₪ נשלח" in r


def test_single_currency_unchanged():
    d = respond("איך אפשר לשלם?", replace(build_ctx({}), invoices=(OpenInvoice("1001", 120000, "ILS"),
                                                                     OpenInvoice("1002", 5000, "ILS"))))
    assert "אפשר לשלם (1,250 ₪) בקישור המאובטח" in d.reply
    assert d.escalate == Escalation.NONE and "mixed_currency" not in d.tags


def test_mixed_without_link_unchanged():
    d = respond("איך אפשר לשלם?", replace(build_ctx({}), invoices=MIXED, payment_link=""))
    assert "https://" not in d.reply and "נשלח לכם פרטי תשלום בהקדם" in d.reply
