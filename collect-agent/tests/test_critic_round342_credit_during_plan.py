"""מבקר סבב 342: תקיפת 535 (פסיק עשרוני), 536 (AAA שני מטבעות, BBB קוד מטבע) + זיכוי בזמן הסדר תשלומים.

נבדק [מאומת]:
  ✓ 535: «12,50» ⇒ 12.50 ₪, «1,50» ⇒ 1.50, «750,00 ₪» ⇒ 750, «1,500»/«12,500» ⇒ אלפים, «2,000,50» ⇒ 2,000.50.
    ℹ️ «1,5»/«1,2» ⇒ 1 ₪ (ספרה אחת אחרי הפסיק נבלעת); «0,50» ⇒ אין סכום.
  ✓ 536 AAA: חוב מעורב — «300 דולר ו-500 שקל» / «I paid $300 and 500 nis» ⇒ «חלק (500 ₪ + $300)».
    BBB: «I paid EUR 750»/«EUR750»/«USD 300»/«ILS 500»/«NIS 500» על חוב באותו מטבע ⇒ הסכום.
    ℹ️ «300 דולר, 500 שקל» / «300 דולר ועוד 500» / «…ו-500 שקל ו-200 שקל» ⇒ חלקי מוקטן (לא «הכול» — בטוח).
  🟠 CCC · app/conversation.py → extract_paid_in_debt (536): חוב **שקלי בלבד** —
    «שילמתי 300 דולר ו-500 שקל» ⇒ אין סכום ⇒ «טוען/ת ששילם/ה 1,200 ₪» (מלוא החוב),
    למרות ש-500 ₪ במטבע החוב. אותו פתרון של AAA לא חל כשהחוב חד-מטבעי.
  🟡 DDD · אותה פונקציה: פועל עברי + קוד מטבע — «שילמתי USD 300» על חוב דולרי ⇒ מלוא החוב ($1,200)
    (באנגלית «I paid USD 300» ⇒ $300).
  🟡 EEE · app/service.py → plan_progress / sync: זיכוי במקור בזמן הסדר מאושר — הסדר 3×400 על 1,200 ₪,
    החשבונית יורדת ל-700 (זיכוי 500, הלקוח לא שילם) ⇒ plan_progress: paid=500, done=1 («תשלום 1 שולם»), next=תשלום 2;
    אין כרטיס לבעל העסק (audit: רק sync). עלייה בסכום בזמן הסדר כבר מסומנת (מבקר 203, `_plan_raised`) — ירידה לא.
    ההחמצה של תשלום 1 מוסתרת, והיתרה (700) נמוכה מסכום התשלומים שנותרו (800). (ה«נגבה» בדשבורד לא מנופח ✓.)
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from app.conversation import OpenInvoice, respond
from evals.harness import build_ctx


def _ctx(*invs):
    return replace(build_ctx({}), invoices=tuple(invs))


ILS = _ctx(OpenInvoice("1001", 120000, "ILS"))
USD = _ctx(OpenInvoice("1001", 120000, "USD"))
MIXED = _ctx(OpenInvoice("1001", 120000, "ILS"), OpenInvoice("1002", 50000, "USD"))


@pytest.mark.parametrize(("ctx", "text", "agorot"), [
    (ILS, "שילמתי 12,50", 1250), (ILS, "שילמתי 750,00 ₪", 75000), (ILS, "שילמתי 1,500", 150000),
    (MIXED, "שילמתי 300 דולר ו-500 שקל", 50000), (USD, "I paid USD 300", 30000), (ILS, "I paid NIS 500", 50000),
])
def test_535_536_controls(ctx, text, agorot):
    assert respond(text, ctx).paid_agorot == agorot


@pytest.mark.xfail(strict=True, reason="CCC: חוב שקלי — «300 דולר ו-500 שקל» ⇒ מלוא החוב")
def test_ils_debt_dollar_and_shekel_payment():
    r = respond("שילמתי 300 דולר ו-500 שקל", ILS)
    assert r.paid_agorot == 50000


@pytest.mark.xfail(strict=True, reason="DDD: «שילמתי USD 300» ⇒ מלוא החוב")
def test_hebrew_verb_currency_code():
    assert respond("שילמתי USD 300", USD).paid_agorot == 30000


def _plan_with_credit(svc, fake_gi):
    svc.sync()
    pid = svc.propose_plan(1, 3)
    svc.approve_plan(pid, confirm_amount=True)
    fake_gi.docs[0]["amount"] = "700.00"   # זיכוי 500 ₪ במקור; הלקוח לא שילם דבר
    svc.sync()
    return pid


def test_credit_during_plan_not_collected(svc, fake_gi):
    _plan_with_credit(svc, fake_gi)
    assert svc.dashboard()["totals"]["collected_agorot"] == 0


@pytest.mark.xfail(strict=True, reason="EEE: זיכוי בזמן הסדר נספר כתשלום 1, בלי כרטיס")
def test_credit_during_plan_flagged_not_counted(svc, fake_gi):
    pid = _plan_with_credit(svc, fake_gi)
    prog = svc.plan_progress(svc.db.one("SELECT * FROM plans WHERE id=?", (pid,)))
    flagged = svc.db.one("SELECT count(*) n FROM messages WHERE needs_owner=1")["n"]
    assert prog["done"] == 0 or flagged >= 1
