"""מבקר סבב 408 — כרטיסי מערכת ונתיב ההסדר ללקוח מסומן ר-6 (תקיפת 621–626 מהצד שאינו טיוטת שיחה).

נבדק ומחזיק (בקרה): חשבונית חדשה שמגיעה מסנכרון אחרי הסימון — לא נוצרת תזכורת/טיוטה/כרטיס עם קישור.
626 ⇒ ZZZZZ/XXXXX/YYYYY ✓ (נבדקו ב-407 — הפכו לרגילות ע״י המנהל).

AAAAAA 🔴 · `app/service.py` → `propose_plan` / `approve_plan` (אין בדיקת `OWNER_HOLDS`): כל ההגנות של 621–626
יושבות ב-`inbox.approve_draft`, אבל הצעת הסדר נשלחת מנתיב אחר. ללקוח שמסומן קטין/ה / נפטר/ה / חדלות פירעון —
«הצע הסדר» ⇒ «אשר» ⇒ טיוטת `plan_offer` נשלחת מיד: «הצעת פריסה לחשבונית 1001 … 3 תשלומים של 400 ₪» — בדיוק מה
ש-ר-6 אוסר, בלי confirm_hold, בלי ⛔. הצעה: `propose_plan` ו-`approve_plan` דוחים תחת `OWNER_HOLDS` (ValueError
בעברית, כמו `_hold_blocks`), וב-/app/ וב-/ui הכפתור כבוי עם הסבר.

BBBBBB 🟡 · `app/service.py` → יצירת כרטיס `plan_missed` (+ `set_hold` שלא נוגע ב-plans): הסדר שאושר לפני הסימון
נשאר approved ⇒ «הוחמץ» ⇒ הכרטיס אומר «ללקוח יש השהיה נוספת (למשל «שילמתי» או מחלוקת) … אפשר גם להציע הסדר חדש» —
לא מזכיר שהלקוח קטין/ה ומנחה לגבייה (שמובילה ל-AAAAAA). הצעה: `set_hold` מסמן הסדרים פעילים (superseded/held), או
כרטיס plan_missed תחת ר-6 = «הלקוח מסומן (קטין/ה) — ההסדר נעצר» בלי הצעת הסדר חדש."""
from dataclasses import replace
from datetime import timedelta

import pytest

from tests.conftest import gi_doc

SENT = ("approved", "sending", "sent", "sent_dry_run")


def _trial(svc):
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat())


def test_new_invoice_after_hold_no_reminder_control(svc, fake_gi):
    svc.sync()
    _trial(svc)
    assert svc.inbox is not None   # מאתחל את טבלת drafts
    svc.set_hold(1, "minor")
    fake_gi.docs.append(gi_doc(9, amount="800.00", client_id="cl1",
                               due=(svc.clock().date() - timedelta(days=3)).isoformat()))
    svc.sync()
    svc.plan()
    svc.dispatch()
    assert svc.db.one("SELECT 1 FROM invoices WHERE customer_id=1 AND number='1009'")
    assert not svc.db.q("SELECT r.id FROM reminders r JOIN invoices i ON i.id=r.invoice_id WHERE i.customer_id=1")
    assert not svc.db.q("SELECT id FROM drafts WHERE customer_id=1")


@pytest.mark.parametrize("hold", ["minor", "deceased", "insolvency"])
@pytest.mark.xfail(strict=True, reason="AAAAAA: הצעת הסדר נשלחת ללקוח מסומן ר-6 (propose/approve_plan בלי בדיקת hold)")
def test_plan_offer_not_sent_to_held_customer(svc, fake_gi, hold):
    svc.sync()
    _trial(svc)
    assert svc.inbox is not None   # מאתחל את טבלת drafts
    svc.set_hold(1, hold)
    try:
        pid = svc.propose_plan(1, 3)
        if pid:
            svc.approve_plan(pid)
    except ValueError:
        pass
    sent = svc.db.q("SELECT id FROM drafts WHERE customer_id=1 AND intent='plan_offer' AND status IN (?,?,?,?)", SENT)
    assert not sent


@pytest.mark.xfail(strict=True, reason="BBBBBB: כרטיס plan_missed ללקוח מסומן ר-6 מציע הסדר חדש ולא מזכיר את הסימון")
def test_plan_missed_card_for_held_customer(svc, fake_gi, clock):
    svc.sync()
    assert svc.inbox is not None   # מאתחל את טבלת drafts
    pid = svc.propose_plan(1, 3)
    _trial(svc)
    svc.approve_plan(pid)
    svc.set_hold(1, "minor")
    for _ in range(5):
        clock.now += timedelta(days=12)
        _trial(svc)
        svc.sync()
        svc.plan()
    m = svc.db.one("SELECT body FROM messages WHERE intent='plan_missed' AND customer_id=1")
    assert m is None or ("להציע הסדר חדש" not in m["body"] and "קטין" in m["body"])
