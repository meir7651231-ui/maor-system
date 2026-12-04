"""מבקר סבב 401 — ההתממה מול מרשם בקשות הפרטיות (המשך 615/616).

PPPPP 🟡 `app/service.py` → `_purge_rows` (+ `app/dsr.py` → `sweep`): 615 קובע «בקשת מחיקה לא דוחה — ההתממה
עונה עליה», אבל ההתממה **לא סוגרת** את בקשת המחיקה ⇒ המרשם ממשיך להציג אותה פתוחה (בלי לקוח), ו-`sweep` פותח
כרטיסים «נותרו 5 ימים להשיב…» ואז «⚠️ בקשת מחיקת מידע עברה את המועד» — התראת הפרה על מחיקה שכבר בוצעה.
הצעה: התממה ⇒ בקשות deletion פתוחות של הלקוח נסגרות (done + תיעוד «נמחק בהתממה», audit).

המשך (לא ממצא נפרד): ריצת ההתממה הבאה (`_close_purged_cards`, מנהל 616) מורידה בשקט גם את התראת האיחור הזו
(needs_owner=0) — בעוד הבקשה ממשיכה להופיע במרשם «באיחור». כרטיס עם תוכן אמיתי שנוצר *אחרי* ההתממה נסגר כמו כרטיס
שהתרוקן. סגירת הבקשה בהתממה פותרת את שניהם."""
from dataclasses import replace
from datetime import timedelta

import pytest

from app import dsr


@pytest.fixture
def purged_with_deletion(svc, fake_gi, clock):
    svc.sync()
    c = svc.db.one("SELECT * FROM customers WHERE phone LIKE '05%' AND opted_out=0 ORDER BY id")
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat())
    for i in svc.db.q("SELECT id FROM invoices WHERE customer_id=? AND status='open'", (c["id"],)):
        svc.mark_paid_outside(i["id"])
    clock.now += timedelta(days=95)
    dsr.open_request(svc, c["id"], "deletion", "sms", note="נא למחוק את פרטיי")
    assert svc.purge_closed()["customers"] == 1   # בקרה (615): מחיקה לא דוחה
    assert svc.db.one("SELECT phone FROM customers WHERE id=?", (c["id"],))["phone"] is None
    return c


@pytest.mark.xfail(strict=True, reason="PPPPP: בקשת המחיקה שההתממה ענתה עליה נשארת פתוחה במרשם")
def test_purge_closes_answered_deletion_request(svc, purged_with_deletion):
    c = purged_with_deletion
    assert svc.db.one("SELECT status FROM dsr WHERE customer_id=?", (c["id"],))["status"] != "open"


@pytest.mark.xfail(strict=True, reason="PPPPP: התראת «עברה את המועד» על מחיקה שכבר בוצעה")
def test_no_overdue_alarm_for_deletion_done_by_purge(svc, purged_with_deletion, clock):
    clock.now += timedelta(days=35)
    dsr.sweep(svc)
    late = svc.db.q("SELECT body FROM messages WHERE intent='dsr' AND needs_owner=1 AND body LIKE '%עברה את המועד%'")
    assert not late, [r["body"] for r in late]

