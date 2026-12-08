"""מבקר סבב 438 · WWWWWWW — מועד התשלום של חשבונית נדחה קדימה (ייבוא CSV חוזר / סנכרון API עם dueDate
חדש) אחרי שנבנתה עליה תזכורת ⇒ התזכורת הישנה נשארת חיה, מאושרת ונשלחת «טרם סומנה כשולמה» שישה שבועות
**לפני** המועד החדש. `_refresh_before_send` בודק סטטוס וסכום בלבד, לא את המועד.
בעלים: גבייה סוכן · `app/service.py` → `_refresh_before_send` (+ `_plan_customer`).
בקרות: סכום שהשתנה בייבוא חוזר מתעדכן בנוסח; שורה כפולה בקובץ נדחית גלויה.
"""
from dataclasses import replace
from datetime import timedelta

import pytest

H = "מספר חשבונית,שם לקוח,טלפון,סכום,תאריך פירעון\n"


def _csv(svc):
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat(),
                    source_system="csv")


def _row(amount="1200", due="01/10/2026"):
    return (H + f"5001,דנה,050-1234567,{amount},{due}\n").encode()


@pytest.mark.xfail(strict=True, reason="WWWWWWW: מועד שנדחה קדימה לא עוצר תזכורת קיימת (CSV)")
def test_csv_due_moved_forward_after_approval_not_sent(svc, clock):
    _csv(svc)
    svc.import_csv(_row())
    rid = svc.plan()[0]
    svc.approve(rid, confirm_open=True)
    svc.import_csv(_row(due="20/12/2026"))   # היום 8.11 ⇒ עוד לא הגיע המועד
    assert svc.dispatch() == []


@pytest.mark.xfail(strict=True, reason="WWWWWWW: מועד שנדחה קדימה לא עוצר תזכורת קיימת (API)")
def test_api_due_moved_forward_not_sent(svc, fake_gi, clock):
    svc.sync()
    rid = svc.plan()[0]
    svc.approve(rid)
    fake_gi.docs[0]["dueDate"] = "2026-12-20"
    svc.sync()
    assert svc.db.one("SELECT due FROM invoices WHERE number='1001'")["due"] == "2026-12-20"
    assert all(d["reminder_id"] != rid for d in svc.dispatch())


def test_control_amount_change_rebuilds_body(svc, clock):
    _csv(svc)
    svc.import_csv(_row())
    rid = svc.plan()[0]
    svc.import_csv(_row(amount="400"))
    assert "400 ₪" in svc.db.one("SELECT body FROM reminders WHERE id=?", (rid,))["body"]


def test_control_duplicate_row_rejected(svc):
    _csv(svc)
    r = svc.import_csv(_row() + "5001,דנה,050-1234567,800,01/10/2026\n".encode())
    assert r["imported"] == 1 and r["errors"] and "כפול" in r["errors"][0]["error"]
    assert svc.db.one("SELECT amount_agorot FROM invoices")["amount_agorot"] == 120000
