"""מבקר סבב 409 — «חידוש» (resume) אחרי סימון ר-6 · תקיפת 628.

628 ⇒ AAAAAA ✓ · BBBBBB ✓ (הפכו לרגילות ע״י המנהל). נתקף: עמוד /p/ ללקוח מסומן — בלי קישור תשלום ופעולות נדחות
(`landing_action` → held); הצעת פריסה שאושרה וממתינה לחלון לפני הסימון — נעצרת (`_hold_pending_drafts` כולל approved).

«חידוש» — מחזיק (בקרות): תזכורת שבוטלה בסימון לא יוצאת מעצמה; ביום שאחרי היא חוזרת **לאישור** (requires_approval) ולא
נשלחת; טיוטת «איך משלמים» שנעצרה חוזרת לתור ולא נשלחת בלי אישור; אישור על יתרה שהשתנתה בזמן ההשהיה ⇒ נחסם
(`amount_changed`) עם כרטיס «לא נשלחה».

CCCCCC 🟢 · `app/service.py` → `_revive_held_drafts`: מחזיר לתור תשובת גבייה («אפשר לשלם (1,200 ₪) בקישור…») גם כשהחוב
שולם/נסגר בזמן ההשהיה — הכרטיס לא אומר שהחשבונית סגורה (amount_check ריק, בלי תג), בעל העסק מאשר ⇒ «לא נשלחה». רעש
ובלבול, לא דליפה. הצעה: לא להחזיר טיוטת כסף כשאין ללקוח חשבונית פתוחה (או להחזיר עם ⚠ «החשבונית נסגרה בינתיים»)."""
from dataclasses import replace
from datetime import timedelta

import pytest


def _trial(svc):
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat())


def _reminders(svc):
    return svc.db.q("SELECT r.status, r.requires_approval FROM reminders r JOIN invoices i ON i.id=r.invoice_id "
                    "WHERE i.customer_id=1")


def test_resume_reminders_come_back_for_approval_only_control(svc, fake_gi, clock):
    assert svc.inbox is not None
    svc.sync()
    _trial(svc)
    svc.plan()
    svc.set_hold(1, "minor")
    svc.resume_customer(1)
    for _ in range(3):
        clock.now += timedelta(days=1)
        _trial(svc)
        svc.sync()
        svc.plan()
        svc.dispatch()
    assert not svc.db.q("SELECT id FROM messages WHERE customer_id=1 AND direction='out'")
    assert all(r["status"] in ("pending_approval", "cancelled") for r in _reminders(svc))


def _revived_after_paid(svc):
    assert svc.inbox is not None
    svc.sync()
    _trial(svc)
    did = svc.inbound("sms", "050-1234567", "איך משלמים?")["draft_id"]
    svc.set_hold(1, "minor")
    svc.mark_paid_outside(1)
    svc.resume_customer(1)
    return did


def test_revived_stale_money_draft_not_sent_control(svc, fake_gi):
    did = _revived_after_paid(svc)
    res = svc.inbox.approve_draft(did)
    assert res["status"] == "rejected" and res["decided_by"] == "system:amount_changed"
    assert not svc.db.q("SELECT id FROM messages WHERE customer_id=1 AND direction='out'")


@pytest.mark.xfail(strict=True, reason="CCCCCC: חידוש מחזיר לתור תשובת גבייה על חוב שנסגר בזמן ההשהיה, בלי סימון")
def test_revived_money_draft_for_closed_debt_flagged_or_not_revived(svc, fake_gi):
    did = _revived_after_paid(svc)
    card = next((x for x in svc.inbox.drafts() if x["id"] == did), None)
    assert card is None or "נסגר" in (card["owner_summary"] or "") or any("closed" in t for t in card["tags"])
