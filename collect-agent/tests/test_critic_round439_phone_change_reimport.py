"""מבקר סבב 439 · בקרות — ייבוא CSV חוזר שבו הטלפון של הלקוח השתנה (נוצר לקוח חדש והחשבונית עוברת אליו):
השהיית מחלוקת עוברת יחד איתה, סולם 3 התזכורות לא מתאפס, ו-`no_due` (מנהל 681/682) לא כולל שורות ששולמו.
אין ממצא חדש בסבב; WWWWWWW (מועד שנדחה קדימה) עדיין פתוח — `tests/test_critic_round438_due_moved_forward.py`.
"""
from dataclasses import replace
from datetime import timedelta

H = "מספר חשבונית,שם לקוח,טלפון,סכום,תאריך פירעון\n"


def _csv(svc):
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat(),
                    source_system="csv")


def _row(phone):
    return (H + f"5001,דנה,{phone},1200,01/10/2026\n").encode()


def _send_all(svc):
    for rid in svc.plan():
        svc.approve(rid, confirm_open=True)
        svc.dispatch()


def test_control_dispute_pause_follows_new_phone(svc, clock):
    _csv(svc)
    svc.import_csv(_row("050-1234567"))
    _send_all(svc)
    assert svc.inbound("sms", "972501234567", "החשבונית הזו שגויה, אני לא חייבת את הסכום הזה")["intent"] == "dispute"
    svc.import_csv(_row("052-9999999"))
    inv = svc.db.one("SELECT customer_id FROM invoices WHERE number='5001'")
    cust = svc.db.one("SELECT paused_reason FROM customers WHERE id=?", (inv["customer_id"],))
    assert cust["paused_reason"] == "dispute"
    assert svc.plan() == []


def test_control_ladder_not_reset_by_new_phone(svc, clock):
    _csv(svc)
    for _ in range(12):
        svc.import_csv(_row("050-1234567"))
        _send_all(svc)
        clock.now += timedelta(days=4)
    assert svc.db.one("SELECT COUNT(*) n FROM reminders WHERE status='sent_dry_run'")["n"] == 3
    for _ in range(10):
        clock.now += timedelta(days=4)
        svc.import_csv(_row("052-9999999"))
        _send_all(svc)
    assert svc.db.one("SELECT COUNT(*) n FROM reminders WHERE status='sent_dry_run'")["n"] == 3


def test_control_no_due_skips_paid_rows(svc):
    _csv(svc)
    r = svc.import_csv(("מספר חשבונית,שם לקוח,טלפון,סכום,סטטוס\n"
                        "5001,דנה,050-1234567,1200,פתוחה\n5003,רון,050-7654321,500,שולם\n").encode())
    assert r["no_due"] == ["5001"]
