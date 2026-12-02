"""מבקר סבב 366: תקיפת מנהל 569 (CCCC — סיבה ומספר בכרטיס «מסמך פגום») + ביטול/תיקון של פעולות בעל העסק.

נבדק [מאומת]:
  ✓ 569 CCCC: סנכרון עם 3 מסמכים פגומים (מטבע «XYZ», סכום «abc», מטבע «BTC» + מספר עם טלפון) ⇒ כרטיס אחד:
    «3 מסמכים… (מטבע / סכום או תאריך)… מספרי מסמך: 1001, 1002. קוד מטבע לא מוכר — יש לתקן את המטבע»;
    המספר עם הטלפון לא מוצג (✓ פרטיות).
    ℹ️ «3 מסמכים» אבל רק 2 מספרים — בלי לציין שמספר אחד הוסתר.
  🟡 DDDD · app/service.py → mark_paid_outside + sync (ואין נקודת קצה לביטול):
    «שולם» ידני (גם של עובד/ת — 344ℹ️) הוא **סופי** —
    אין ביטול/פתיחה מחדש: אחרי 3 סנכרונים שבועיים שבהם המקור עדיין מציג את 1001 כפתוחה (1,200 ₪), החשבונית נשארת סגורה,
    התזכורת מבוטלת, הדשבורד סופר 1,200 ₪ «נגבה», ואין כרטיס לבעל העסק. לחיצה בטעות (החימוש הדו-שלבי מקטין, לא מונע) =
    חוב שנעלם מהגבייה לתמיד. (קרוב ל-326ℹ️ — «אין אות»; כאן גם אין דרך לתקן.)
"""
from __future__ import annotations

from datetime import timedelta

import pytest

from tests.conftest import gi_doc


def test_569_card_names_reason_and_numbers(svc, fake_gi):
    a = gi_doc(1)
    a["currency"] = "XYZ"
    b = gi_doc(2, phone="+972-52-7654321", name="יוסי לוי")
    b["amount"] = "abc"
    fake_gi.docs[:] = [a, b, gi_doc(5)]
    svc.sync()
    body = svc.db.one("SELECT body FROM messages WHERE needs_owner=1")["body"]
    assert "מטבע" in body and "1001" in body and "1002" in body


def _mark_then_syncs(svc, fake_gi, clock):
    svc.sync()
    svc.plan()
    iid = svc.db.one("SELECT id FROM invoices WHERE number='1001'")["id"]
    svc.mark_paid_outside(iid, "owner")
    for _ in range(3):
        clock.now += timedelta(days=7)
        svc.sync()
        svc.plan()
    return iid


@pytest.mark.xfail(strict=True, reason="DDDD: «שולם» ידני סופי — אין ביטול ואין כרטיס כשהמקור נשאר פתוח")
def test_mistaken_mark_paid_recoverable(svc, fake_gi, clock):
    iid = _mark_then_syncs(svc, fake_gi, clock)
    has_undo = any(hasattr(svc, n) for n in ("reopen_invoice", "undo_mark_paid", "unmark_paid"))
    card = svc.db.one("SELECT count(*) n FROM messages WHERE needs_owner=1 AND body LIKE '%1001%'")["n"]
    assert has_undo or card >= 1, iid
