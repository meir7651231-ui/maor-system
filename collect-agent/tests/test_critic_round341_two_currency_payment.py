"""מבקר סבב 341: תקיפת מנהל 534 (YY חוב מעורב, XX «I paid €750») + מטבע שהשתנה במקור אחרי אישור.

נבדק [מאומת]:
  ✓ 534 YY: חוב 1,200 ₪ + $500 — «שילמתי 300 דולר»/«I paid $300» ⇒ «חלק ($300)»; «300» / «1,200 ₪» ⇒ חלק בשקלים;
    חוב משולש (₪+$+€) — «200 יורו»/«I paid €300» ⇒ €. XX: «I paid €750»/«I paid € 750» על חוב באירו ⇒ €750.
  ✓ מטבע שהשתנה במקור (₪ ⇒ $) אחרי אישור תזכורת ⇒ התזכורת מבוטלת + כרטיס לבעל העסק «המטבע של חשבונית 1001 השתנה:
    1,200 ₪ ⇒ $1,200. לא נשלחות תזכורות…»; dispatch ⇒ כלום.
  🟠 AAA · app/conversation.py → extract_paid_in_debt (534): תשלום בשני מטבעות בהודעה אחת על חוב מעורב —
    «שילמתי 300 דולר ו-500 שקל» / «I paid $300 and 500 nis» ⇒ אין סכום ⇒ «טוען/ת ששילם/ה 1,200 ₪ + $500» (הכול שולם).
    בסדר ההפוך («500 שקל ו-300 דולר») ⇒ «חלק (500 ₪)» (מחמיץ את ה-$300, אבל לא מציג «הכול»).
  🟡 BBB · אותה פונקציה: קוד מטבע לפני הסכום — «I paid EUR 750» על חוב באירו ⇒ מלוא החוב (€5,000).
  ℹ️ תשלום-יתר במטבע אחד בחוב מעורב («שילמתי 700 דולר» על $500) ⇒ «חלק ($700)».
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


@pytest.mark.parametrize(("ctx", "text", "agorot"), [
    (MIXED, "שילמתי 300 דולר", 30000), (MIXED, "I paid $300", 30000), (MIXED, "שילמתי 300", 30000),
    (MIXED, "שילמתי 500 שקל ו-300 דולר", 50000), (EUR, "I paid €750", 75000), (EUR, "I paid € 750", 75000),
])
def test_534_controls(ctx, text, agorot):
    assert respond(text, ctx).paid_agorot == agorot


def test_currency_changed_in_source_after_approve(svc, fake_gi):
    svc.sync()
    svc.plan()
    rid = svc.db.q("SELECT id FROM reminders ORDER BY id")[0]["id"]
    svc.approve(rid)
    fake_gi.docs[0]["currency"] = "USD"
    svc.sync()
    assert svc.db.one("SELECT status FROM reminders WHERE id = ?", (rid,))["status"] == "cancelled"
    assert svc.db.one("SELECT count(*) n FROM messages WHERE intent = 'currency_changed'")["n"] == 1


@pytest.mark.xfail(strict=True, reason="AAA: «300 דולר ו-500 שקל» על חוב מעורב ⇒ «שילם/ה הכול»")
@pytest.mark.parametrize("text", ["שילמתי 300 דולר ו-500 שקל", "I paid $300 and 500 nis"])
def test_two_currency_payment_not_all(text):
    r = respond(text, MIXED)
    assert "ששילם/ה 1,200 ₪ + $500. התזכורות" not in r.owner_summary


@pytest.mark.xfail(strict=True, reason="BBB: «I paid EUR 750» ⇒ מלוא החוב")
def test_currency_code_prefix():
    assert respond("I paid EUR 750", EUR).paid_agorot == 75000
