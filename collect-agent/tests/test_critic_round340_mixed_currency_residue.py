"""מבקר סבב 340 (אבן דרך): תקיפת מנהל 532 (SS/TT/UU/VV) ו-533 (PP), ותחום חדש — יתרות זניחות מהמקור.

נבדק [מאומת]:
  ✓ 532 SS: חוב דולרי — «750 דולר»/«I paid $750» ⇒ «חלק ($750)»; TT «750 ₪» על חוב דולרי/אירו ⇒ לא מחולץ;
    UU «750 יורו» על חוב שקלי ⇒ לא מחולץ; על חוב באירו — «750 יורו»/«€750»/«750€»/«750 euros» ⇒ €750.
    VV: קובץ 3-עשרוני («1200.000» + «850.500») ⇒ 1,200 + 850.50, בלי שגיאות.
  ✓ 533 PP: «אלף 500» ⇒ 1,500, «2 אלף 300» ⇒ 2,300; «אלף 2026»/«אלף 15.11»/«אלף 3 תשלומים» ⇒ 1,000 (לא נבלע).
  🟠 YY · app/conversation.py → extract_paid_amount (532, בדיקת מטבע מול החוב): לקוח עם חוב **מעורב** (1,200 ₪ + $500) —
    «שילמתי 500 דולר» / «300 דולר» / «I paid $300» ⇒ אין סכום ⇒ לבעל העסק «טוען/ת ששילם/ה 1,200 ₪ + $500»
    (הכול שולם), כש«300 ₪» באותו לקוח ⇒ «חלק (300 ₪)». הדולר נבדק מול המטבע הראשון בלבד.
  🟡 XX · אותה פונקציה: «I paid €750» על חוב באירו ⇒ מלוא החוב (€5,000); «I paid 750 euros»/«שילמתי €750» ⇒ תקין.
  🟡 ZZ · app/service.py → plan: יתרה זניחה מהמקור (שארית עיגול) — חשבונית 0.01 ₪ / 0.50 ₪ פתוחה ⇒ תזכורת
    «חשבונית 1001 ע"ס 0.01 ₪ טרם סומנה כשולמה» (SMS + מייל). ממתינה לאישור — אבל במצב אישור אוטומטי נשלחת.
    הצעה: סף יתרה מינימלית (הכרעת בעלים) ⇒ כרטיס «יתרה זניחה» במקום תזכורת.
  ℹ️ «שילמתי 750, אסמכתא $12345» ⇒ אין סכום (סימן $ בהפניה חוסם) — נדיר.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from app.conversation import OpenInvoice, respond
from evals.harness import build_ctx


def _ctx(*invs):
    return replace(build_ctx({}), invoices=tuple(invs))


MIXED = _ctx(OpenInvoice("1001", 120000, "ILS"), OpenInvoice("1002", 50000, "USD"))
EUR = _ctx(OpenInvoice("1001", 500000, "EUR"))
USD = _ctx(OpenInvoice("1001", 120000, "USD"))


@pytest.mark.parametrize(("ctx", "text", "agorot"), [
    (USD, "שילמתי 750 דולר", 75000), (USD, "I paid $750", 75000), (USD, "שילמתי 750 ₪", None),
    (EUR, "שילמתי 750 יורו", 75000), (EUR, "שילמתי €750", 75000), (EUR, "I paid 750 euros", 75000),
    (MIXED, "שילמתי 300 ₪", 30000),
    (_ctx(OpenInvoice("1001", 120000)), "שילמתי אלף 500", 150000),
    (_ctx(OpenInvoice("1001", 500000)), "שילמתי 2 אלף 300", 230000),
    (_ctx(OpenInvoice("1001", 120000)), "שילמתי אלף 3 תשלומים", 100000),
])
def test_532_533_controls(ctx, text, agorot):
    assert respond(text, ctx).paid_agorot == agorot


@pytest.mark.xfail(strict=True, reason="YY: חוב מעורב ₪+$ — תשלום דולרי מוצג כאילו הכול שולם")
@pytest.mark.parametrize("text", ["שילמתי 300 דולר", "שילמתי 500 דולר", "I paid $300"])
def test_mixed_debt_dollar_payment(text):
    r = respond(text, MIXED)
    assert r.paid_agorot is not None and "1,200 ₪ + $500. התזכורות" not in r.owner_summary


@pytest.mark.xfail(strict=True, reason="XX: «I paid €750» על חוב באירו ⇒ מלוא החוב")
def test_english_euro_prefix_on_eur_debt():
    assert respond("I paid €750", EUR).paid_agorot == 75000


@pytest.mark.xfail(strict=True, reason="ZZ: יתרה זניחה (0.01/0.50 ₪) מקבלת תזכורת")
def test_negligible_balance_no_reminder(svc, fake_gi):
    fake_gi.docs[0]["amount"] = "0.01"
    fake_gi.docs[1]["amount"] = "0.50"
    svc.sync()
    svc.plan()
    rows = svc.db.q("SELECT i.amount_agorot FROM reminders r JOIN invoices i ON i.id = r.invoice_id")
    assert [r["amount_agorot"] for r in rows if r["amount_agorot"] < 100] == []
