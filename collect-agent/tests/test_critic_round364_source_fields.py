"""מבקר סבב 364: תקיפת מנהל 565/566 (AAAA + הכרעת XXX) + שדות חריגים מהמקור (API).

נבדק [מאומת]:
  ✓ 565/566 AAAA: «ORDER-12», «INVOICE-2026-1», «SALES-001», «PROJ-12», «DEMO-5», «WORK-2026-3» ⇒ תזכורת יוצאת עם המספר;
    מספר שהוא לחץ — «PAY NOW», «URGENT-1», «דחוף-1», «תביעה-12», «LAST WARNING», «PAYNOW-12» ⇒ מוסתר, התזכורת יוצאת.
    ℹ️ «FINAL-NOTICE-1» / «1001 FINAL» ⇒ מוצגים (שארית רשימת מילים).
  ✓ 565 XXX (הכרעת «Grok — ראש הצוות», לא בעל העסק): שם עסק פרסומי ⇒ PromoNameNeedsAck; אישור חד-פעמי — בעלים בלבד
    (עובד/ת ⇒ OwnerOnly); «PAYNOW»/«URGENT FIX» ⇒ נחסמים גם עם אישור; המסווג מוקפא (20/30 מוצהר).
  ✓ שדות API: dueDate 1970 / 2099 / «2026-13-45» / ריק ⇒ מועד מוערך (לא מוצג לחייב); documentDate אחרי dueDate ⇒ מוערך;
    סכום שלילי / 0.004 ⇒ לא נקלט; GBP ⇒ «£1,200», JPY/CHF ⇒ קוד + סכום; '' / 'ils' ⇒ ILS.
  🟡 BBBB · app/integrations (מפענח מסמך ה-API של מערכת החשבוניות) / app/service.py → sync: **קוד מטבע לא מוכר** מה-API
    («XYZ») נקלט כמו שהוא ⇒ SMS «חשבונית 1001 ע"ס XYZ 1,200 טרם סומנה כשולמה» — בעוד שב-CSV מטבע לא מוכר נדחה
    (_CURRENCY_ALIASES). אין כרטיס לבעל העסק ואין סימון malformed.
"""
from __future__ import annotations

import pytest

from tests.conftest import gi_doc, no_links


def _sync(svc, fake_gi, **kw):
    d = gi_doc(1)
    d.update(kw)
    fake_gi.docs[:] = [d]
    svc.sync()
    svc.plan()
    return svc.db.one("SELECT currency, due, due_estimated FROM invoices")


@pytest.mark.parametrize("due", ["1970-01-01", "2099-12-31", "2026-13-45", ""])
def test_odd_due_becomes_estimated(svc, fake_gi, due):
    assert _sync(svc, fake_gi, dueDate=due)["due_estimated"] == 1


@pytest.mark.parametrize(("num", "shown"), [("ORDER-12", True), ("SALES-001", True),
                                           ("URGENT-1", False), ("PAY NOW", False)])
def test_566_doc_numbers(svc, fake_gi, num, shown):
    _sync(svc, fake_gi, number=num)
    pv = svc.preview(svc.db.q("SELECT id FROM reminders")[0]["id"])
    sms = [m["body"] for m in pv["messages"] if m["channel"] == "sms"][0]
    assert pv["block_reason"] is None and ((f"חשבונית {num} " in sms) is shown)


def test_unknown_api_currency_not_sent(svc, fake_gi):
    """מנהל 568: BBBB תוקן — היה xfail strict. XYZ ⇒ מסמך פגום, לא נקלט."""
    _sync(svc, fake_gi, currency="XYZ")
    rows = svc.db.q("SELECT id FROM reminders")
    msgs = svc.preview(rows[0]["id"])["messages"] if rows else []
    assert not any("XYZ" in no_links(m["body"]) for m in msgs)   # 684: בלי הטוקן האקראי
