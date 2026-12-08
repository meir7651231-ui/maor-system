"""מנהל 683 (מבקר 438🟠 WWWWWWW): מועד תשלום שנדחה קדימה אחרי שהתזכורת נבנתה.
`_due_moved` רץ גם בתכנון (טיוטה לא מחכה לאישור על מועד שלא הגיע) וגם ברענון שלפני השליחה.
בקרות: מועד שנדחה אבל עדיין בפיגור ⇒ נשלחת; מועד שבעל העסק תיקן לא נדרס ברענון."""
from datetime import timedelta


def _rem(svc, rid):
    return svc.db.one("SELECT * FROM reminders WHERE id=?", (rid,))


def _dana_only(fake_gi):
    fake_gi.docs[:] = [d for d in fake_gi.docs if d["id"] == "doc1"]


def test_plan_cancels_pending_draft_when_due_moved_forward(svc, fake_gi):
    """הטיוטה מבוטלת כבר בתכנון — בעל העסק לא מתבקש לאשר תזכורת על מועד שעוד לא הגיע."""
    svc.sync()
    rid = svc.plan()[0]
    fake_gi.docs[0]["dueDate"] = "2026-12-20"
    svc.sync()
    svc.plan()
    r = _rem(svc, rid)
    assert (r["status"], r["block_reason"]) == ("cancelled", "due_moved")
    assert svc.db.one("SELECT 1 FROM audit WHERE action='due_moved'")


def test_replanned_when_new_due_arrives(svc, fake_gi, clock):
    """אחרי שהמועד החדש עבר — נבנית תזכורת חדשה (אותה רשומה, UNIQUE(invoice_id, step)) לאישור."""
    _dana_only(fake_gi)
    svc.sync()
    rid = svc.plan()[0]
    fake_gi.docs[0]["dueDate"] = "2026-11-20"
    svc.sync()
    assert svc.plan() == []
    clock.now += timedelta(days=14)   # 22.11 > 20.11 + יום
    svc.sync()
    assert svc.plan() == [rid]
    r = _rem(svc, rid)
    assert r["status"] == "pending_approval" and r["block_reason"] is None


def test_refresh_sees_new_due_without_sync(svc, fake_gi):
    """המועד השתנה במקור אחרי הסנכרון האחרון ⇒ הרענון שלפני השליחה מעדכן את invoices.due ולא שולח."""
    _dana_only(fake_gi)
    svc.sync()
    rid = svc.plan()[0]
    svc.approve(rid)
    fake_gi.docs[0]["dueDate"] = "2026-12-20"
    assert svc.dispatch() == []
    assert svc.db.one("SELECT due FROM invoices WHERE number='1001'")["due"] == "2026-12-20"
    assert (_rem(svc, rid)["status"], _rem(svc, rid)["block_reason"]) == ("cancelled", "due_moved")


def test_control_due_moved_but_still_overdue_is_sent(svc, fake_gi):
    _dana_only(fake_gi)
    svc.sync()
    rid = svc.plan()[0]
    svc.approve(rid)
    fake_gi.docs[0]["dueDate"] = "2026-10-20"   # נדחה, אבל 8.11 עדיין אחריו
    svc.sync()
    assert [d["reminder_id"] for d in svc.dispatch()] == [rid]


def test_secondary_invoice_not_yet_due_is_dropped_and_reapproved(svc, fake_gi):
    """שתי חשבוניות של אותה לקוחה בהודעה אחת; מועד השנייה נדחה ⇒ ההודעה נבנית בלעדיה וחוזרת לאישור."""
    fake_gi.docs[:] = [fake_gi.docs[0], {**fake_gi.docs[0], "id": "doc9", "number": "1009",
                                           "amount": "300.00", "dueDate": "2026-10-05"}]
    svc.sync()
    rid = svc.plan()[0]
    assert len(svc.reminder_invoice_ids(rid)) == 2
    svc.approve(rid)
    fake_gi.docs[1]["dueDate"] = "2026-12-20"
    svc.sync()
    assert svc.dispatch() == []
    r = _rem(svc, rid)
    assert (r["status"], r["block_reason"]) == ("pending_approval", "due_moved")
    assert len(svc.reminder_invoice_ids(rid)) == 1
    assert "1009" not in r["body"] and r["amount_agorot"] == 120000


def test_control_owner_fixed_due_not_overridden_by_refresh(svc, fake_gi):
    """מועד שבעל העסק תיקן (due_owner_at) גובר על המקור גם ברענון — התזכורת נשלחת לפי המועד שלו."""
    _dana_only(fake_gi)
    svc.sync()
    iid = svc.db.one("SELECT id FROM invoices WHERE number='1001'")["id"]
    svc.db.x("UPDATE invoices SET due='2026-10-10', due_owner_at='2026-11-01T10:00:00+02:00' WHERE id=?", (iid,))
    rid = svc.plan()[0]
    svc.approve(rid)
    fake_gi.docs[0]["dueDate"] = "2026-12-20"
    svc.sync()
    assert [d["reminder_id"] for d in svc.dispatch()] == [rid]
    assert svc.db.one("SELECT due FROM invoices WHERE id=?", (iid,))["due"] == "2026-10-10"


def test_reason_labelled_in_both_uis():
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    assert "due_moved" in (root / "app/ui.html").read_text(encoding="utf-8")
    assert "due_moved" in (root / "web/src/api.ts").read_text(encoding="utf-8")
