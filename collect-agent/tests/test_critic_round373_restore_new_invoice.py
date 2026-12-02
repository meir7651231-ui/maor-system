"""מבקר סבב 373: תקיפת מנהל 578 (LLLL) + מנהל 579 (NNNN — «שולם» ידני ביומן השלילות).

נבדק [מאומת]:
  ✓ 578 LLLL: זר שאל ואז «מספר שגוי» ⇒ ההודעה שלו בלי תוכן, offered_plan=None (בדיקות 578 + 371).
  🟡 OOOO · app/service.py → customer_data_export (מנהל 578, הלולאה `for prev in reversed(raw_msgs[:i])`): ההסתרה
    הולכת אחורה בלי גבול זמן — כל הודעה נכנסת באותו ערוץ עד סימון «מספר שגוי» קודם. דנה עצמה כתבה «שילמתי אתמול
    בהעברה, תבדקו בבקשה» (8.11); **60 יום אחר כך** מישהו אחר במספר כתב «זה מספר שגוי» ⇒ בייצוא העיון של דנה ההודעה
    שלה מוחלפת ב«התקבלה הודעה ממספר/כתובת שאינם של הלקוח». טענת תשלום של הלקוחה = מידע עליה (סעיף 13), ונמחק מהעיון.
  ✓ 579 NNNN: סימון אחרי הגיבוי ⇒ שחזור ⇒ החשבונית סגורה + שורה בהודעת העצירה (בדיקות 579).
  🟡 PPPP · app/restore_guard.py → paid_marks_apply (+ app/service.py → sync): היומן מוחל רק על חשבוניות **שקיימות**
    ב-DB המשוחזר. חשבונית 1008 שנקלטה מהמקור **אחרי** הגיבוי וסומנה «שולם» ⇒ שחזור (paid_marks=0, הודעת העצירה שותקת)
    ⇒ סנכרון קולט אותה מחדש «פתוחה» ⇒ plan() מכין תזכורת גבייה על חשבונית ששולמה — בדיוק NNNN, לחשבונית חדשה.
"""
from __future__ import annotations

from datetime import timedelta

import pytest

from app import restore_guard
from tests.conftest import gi_doc
from tests.test_mgr579_restore_paid_marks import _noop, _restore


def test_579_mark_after_backup_restored(svc, clock, tmp_path):
    def after(s):
        s.mark_paid_outside(s.db.one("SELECT id FROM invoices WHERE number='1001'")["id"], "owner")
    s2 = _restore(svc, clock, tmp_path, _noop, after)
    assert s2.db.one("SELECT status FROM invoices WHERE number='1001'")["status"] == "closed"


@pytest.mark.xfail(strict=True, reason="PPPP: «שולם» על חשבונית שנקלטה אחרי הגיבוי לא מוחל — נקלטת מחדש פתוחה")
def test_mark_on_invoice_synced_after_backup(svc, fake_gi, clock, tmp_path):
    def after(s):
        fake_gi.docs.append(gi_doc(8))
        s.sync()
        s.mark_paid_outside(s.db.one("SELECT id FROM invoices WHERE number='1008'")["id"], "owner")
    s2 = _restore(svc, clock, tmp_path, _noop, after)
    restore_guard.release(s2.db, actor="owner", note="בדקתי", at=clock().isoformat())
    clock.now += timedelta(days=1)
    s2.sync()
    s2.plan()
    assert s2.db.one("SELECT status FROM invoices WHERE number='1008'")["status"] == "closed"


@pytest.mark.xfail(strict=True, reason="OOOO: הודעת הלקוחה עצמה מלפני 60 יום מוסתרת כהודעת זר")
def test_own_old_message_not_masked(svc, clock):
    svc.sync()
    for r in svc.plan():
        svc.approve(r, confirm_open=True)
    svc.dispatch()
    svc.inbound("sms", "050-1234567", "שילמתי אתמול בהעברה, תבדקו בבקשה")
    clock.now += timedelta(days=60)
    svc.sync()
    svc.inbound("sms", "050-1234567", "זה מספר שגוי")
    cid = svc.db.one("SELECT id FROM customers WHERE external_id='cl1'")["id"]
    bodies = [m["body"] for m in svc.customer_data_export(cid)["messages"]]
    assert any("שילמתי אתמול" in (b or "") for b in bodies)
