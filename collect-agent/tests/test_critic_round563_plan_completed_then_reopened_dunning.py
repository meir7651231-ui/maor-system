"""מבקר סבב 563 (🟡, גבי מנוע): הסדר תשלומים «הושלם» בגלל קובץ «שולם» — וכשהקובץ הבא מחזיר את החשבונית לפתוחה, ההסדר
נשאר «הושלם», ההשהיה לא חוזרת, ודנה נכנסת לגבייה רגילה (תזכורת שלב 1) למרות שסיכמה תשלומים.

[מאומת] מנהל 552: `_complete_missed_plans` (מ-`_resolve_plan_cards` בסוף ייבוא/סנכרון) מסמן הסדר `approved` כ-
`completed` ברגע שכל חשבוניותיו נסגרו, ו-`_release_completed_plan_pause` משחרר את השהיית ההסדר (plan_request ⇒ None).
הקובץ הבא מציג את 9001 שוב «פתוח» ⇒ החשבונית נפתחת + כרטיס `csv_reopened` («אולי הועלה קובץ ישן?») — אבל אין
מסלול הפוך: ההסדר נשאר completed, paused_reason=None, ו-`plan()` למחרת מייצר לדנה תזכורת חדשה (step=1) — דרישת
תשלום רגילה ממי שנמצאת בהסדר מאושר. גם הכרטיס לא מזכיר את ההסדר.
מצופה: חשבונית שנפתחה מחדש בתוך הסדר שהושלם בגללה ⇒ ההסדר חוזר ל-approved (או שהלקוחה נשארת מושהית עד הכרעה),
ולא נוצרת תזכורת גבייה רגילה.
✓ נבדק בלי ממצא: הסדר approved על חשבונית פתוחה ⇒ `plan()` לא מייצר תזכורת חדשה; תשלום חלקי ⇒ נשאר approved (552).
רכיב: app/service.py → `_complete_missed_plans` / `_release_completed_plan_pause` (חד-כיווני) ; מסלול הפתיחה-מחדש
ב-`_ingest_rows` (`csv_reopened` / `api_reopened`) שלא בודק הסדר שהושלם.
"""
from __future__ import annotations

from datetime import timedelta

import pytest

from tests.test_critic_round235_plan_accept_after_csv_change import DANA, H, _plan_sent

OPEN = H + f"9001,דנה כהן,{DANA},d@x.example,1200,פתוח,01/10/26,15/10/26\n"
PAID = H + f"9001,דנה כהן,{DANA},d@x.example,1200,שולם,01/10/26,15/10/26\n"


def _new_reminders(svc, clock):
    clock.now += timedelta(days=1)
    svc.plan()
    return [r["step"] for r in svc.db.q("SELECT step FROM reminders WHERE status='pending_approval'")]


def test_control_approved_plan_no_dunning(svc, clock):
    _plan_sent(svc, clock)
    svc.import_csv(OPEN.encode())
    assert svc.db.one("SELECT status FROM plans")["status"] == "approved"
    assert _new_reminders(svc, clock) == []


@pytest.mark.xfail(strict=True, reason="MMMMMMMMMMMM: הסדר שהושלם לא חוזר כשהחשבונית נפתחת ⇒ תזכורת רגילה")
def test_reopened_invoice_restores_plan(svc, clock):
    _plan_sent(svc, clock)
    svc.import_csv(PAID.encode())
    assert svc.db.one("SELECT status FROM plans")["status"] == "completed"
    clock.now += timedelta(hours=1)
    svc.import_csv(OPEN.encode())
    assert svc.db.one("SELECT status FROM invoices WHERE number='9001'")["status"] == "open"
    assert _new_reminders(svc, clock) == []
