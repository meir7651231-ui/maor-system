"""מבקר סבב 440 · בקרות — תקיפת מנהל 683 (WWWWWWW ✓, `_due_moved`) ותשובה מהטלפון הישן אחרי שינוי טלפון בייבוא.
(א) תזכורת אחרונה (שלב 2) שהמועד שלה נדחה מעט קדימה (בפיגור לשלב 0, לא לשלב 2) ⇒ אין לולאת בנייה-וביטול.
(ב) מועד שהוקדם אחורה ⇒ התזכורת נשלחת כרגיל.
(ג) «שילמתי» מהטלפון הישן ⇒ כרטיס paid_claim שמציין במפורש שהחשבונית עברה לפרטי קשר חדשים.
אין ממצא חדש בסבב.
"""
from dataclasses import replace
from datetime import timedelta

H = "מספר חשבונית,שם לקוח,טלפון,סכום,תאריך פירעון\n"


def _csv(svc):
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat(),
                    source_system="csv")


def _row(due, phone="050-1234567"):
    return (H + f"5001,דנה,{phone},1200,{due}\n").encode()


def _cycle(svc, row):
    svc.import_csv(row)
    new = svc.plan()
    for r in svc.db.q("SELECT id FROM reminders WHERE status='pending_approval'"):
        svc.approve(r["id"], confirm_open=True)
    return new, svc.dispatch()


def test_control_no_churn_when_due_moved_slightly(svc, clock):
    _csv(svc)
    sent = 0
    for _ in range(30):
        if sent >= 2:
            break
        sent += len(_cycle(svc, _row("01/10/2026"))[1])
        clock.now += timedelta(days=1)
    assert sent == 2
    due = (clock.now.date() - timedelta(days=5)).strftime("%d/%m/%Y")
    for _ in range(4):
        assert _cycle(svc, _row(due)) == ([], [])
        clock.now += timedelta(hours=6)
    assert svc.db.one("SELECT COUNT(*) n FROM reminders")["n"] == 2


def test_control_due_moved_backward_still_sends(svc, clock):
    _csv(svc)
    svc.import_csv(_row("01/10/2026"))
    rid = svc.plan()[0]
    svc.approve(rid, confirm_open=True)
    svc.import_csv(_row("15/09/2026"))
    assert [d["reminder_id"] for d in svc.dispatch()] == [rid]


def test_control_paid_claim_from_old_phone_names_moved_invoice(svc, clock):
    _csv(svc)
    svc.import_csv(_row("01/10/2026"))
    rid = svc.plan()[0]
    svc.approve(rid, confirm_open=True)
    svc.dispatch()
    svc.import_csv(_row("01/10/2026", phone="052-9999999"))
    res = svc.inbound("sms", "972501234567", "שילמתי אתמול בהעברה בנקאית")
    assert res["intent"] == "paid_claim" and res["escalate"]
    assert "5001" in res["owner_summary"] and "השתנו" in res["owner_summary"]
