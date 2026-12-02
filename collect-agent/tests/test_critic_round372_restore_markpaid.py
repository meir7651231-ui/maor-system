"""מבקר סבב 372: תקיפת מנהל 577 (שמירת הגדרות באוויר) + תחום חדש — גיבוי מוצפן ⇒ שחזור, מה שקרה **אחרי** הגיבוי.

נבדק [מאומת]:
  ✓ 577: mergeServerForm — עריכה שהוקלדה בזמן שהשמירה באוויר נשארת, «שמירה» פעילה; 21 המסעות (כולל app-promo-ack)
    ירוקים. ℹ️ CI אדום ב-d8e0b7c4/03dbd49c (מנהלים 574/575) על e2e app-promo-ack — המירוץ שתוקן ב-577; שער ה-pre-push
    (573/575/576) מכסה Python בלבד, לא web (npm test / e2e).
  ✓ שחזור (harness של 289, עם יומן ההסרות + יומן השלילות): השהיה + «המשך» אחרי הגיבוי ⇒ «המשך» נשמר; legal hold /
    קטין / פטירה / מחלוקת — בבדיקות 289. ℹ️ הבטחה קצרה מהשיחה («אשלם ב-20») לא נרשמת ביומן (רק הבטחה שבעל העסק אישר) —
    ידוע מ-289ℹ️. ℹ️ שינוי הגדרות אחרי הגיבוי (שם העסק, אישור שם פרסומי) חוזר לקודם — לא מוזכר בהודעת העצירה.
  🟡 NNNN · app/backup.py → restore_backup + app/restore_guard.py (_REV_KINDS / mark_restored) +
    app/service.py → mark_paid_outside: «שולם» ידני שבעל העסק סימן **אחרי** הגיבוי נעלם בשחזור — החשבונית 1001 חוזרת
    «פתוחה», owner_paid_at=None, ואחרי שחרור העצירה plan() מכין תזכורת גבייה על החשבונית ששולמה. אין רישום ביומן
    שמחוץ ל-DB, והודעת העצירה מונה הסרות/הרשאות/השהיות — לא סימוני «שולם». (המקור עדיין מציג אותה פתוחה — זו בדיוק הסיבה
    שבעל העסק סימן ידנית.)
"""
from __future__ import annotations

import pytest

from tests.test_critic_round289_restore_drops_protective_holds import _restored_after


def _mark(s):
    s.mark_paid_outside(s.db.one("SELECT id FROM invoices WHERE number='1001'")["id"], "owner")


def _reminders_1001(s):
    return s.db.q("SELECT r.id FROM reminders r JOIN invoices i ON i.id=r.invoice_id WHERE i.number='1001'")


def test_resume_after_backup_kept(svc, clock, tmp_path):
    s2 = _restored_after(svc, clock, tmp_path, lambda s: (s.set_hold(1, "minor", ""), s.resume_customer(1, "owner")))
    assert s2.db.one("SELECT paused_reason FROM customers WHERE id=1")["paused_reason"] is None


@pytest.mark.xfail(strict=True, reason="NNNN: «שולם» ידני אחרי הגיבוי נעלם בשחזור ⇒ תזכורת על חשבונית ששולמה")
def test_manual_paid_survives_restore(svc, clock, tmp_path):
    s2 = _restored_after(svc, clock, tmp_path, _mark)
    assert s2.db.one("SELECT owner_paid_at FROM invoices WHERE number='1001'")["owner_paid_at"]
    assert not _reminders_1001(s2)
