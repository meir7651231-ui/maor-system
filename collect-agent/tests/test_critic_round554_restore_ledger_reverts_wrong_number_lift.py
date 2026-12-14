"""מבקר סבב 554 (🟡, גבייה סוכן): שחזור גיבוי מבטל בשקט את «חידוש» בעל העסק אחרי «מספר שגוי» (מנהל 658).

[מאומת] 658: זר כתב «זה לא המספר של דנה» ⇒ `opted_out=1` + הטלפון הישן **והמייל הקיים** נכנסים לרשימת ההסרה
(reason='wrong_number', וגם ל-OPTOUT_LEDGER). המקור נתן נייד חדש ⇒ כרטיס ⇒ בעל העסק לוחץ «חידוש»
(`lift_wrong_number_optout`) ⇒ opted_out=0, תזכורות לנייד החדש. גיבוי נלקח **אחרי** החידוש (opted_out=0 בגיבוי).
שחזור הגיבוי ⇒ `restore_guard.ledger_apply` עובר על כל לקוח עם opted_out=0 ומסיר כל מי שהטלפון **או המייל** שלו
ביומן — המייל של דנה ביומן (מ«מספר שגוי» של הזר) ⇒ opted_out=1 שוב. הודעת העצירה אומרת «0 הסרות שנוספו אחרי הגיבוי
הוחזרו» (נכון — זו לא הסרה חדשה), כרטיס `wrong_number_new_contact` לא עולה שוב (הטלפון לא השתנה), ואחרי שחרור
העצירה + סנכרון + plan ⇒ 0 תזכורות לדנה. החוב פשוט יוצא מהגבייה, בלי שאיש יודע; רק לחיצת «חידוש» חוזרת (אם בעל
העסק זוכר) מחזירה אותו.
מצופה: הלקוחה שבגיבוי opted_out=0 אחרי חידוש-658 לא מוסרת שוב בגלל שורות `wrong_number` ביומן שקדמו לחידוש (או
לפחות: נספרת בהודעת העצירה + כרטיס). הסרה של הלקוחה עצמה נשארת מוחלת (בקרה).
✓ נבדק בלי ממצא: הוספת מייל ללקוח בלי מזהה (מפתח phone:⇒email:) ⇒ `_api_contact_changed` מעביר את החשבונית
ומצבי עצירה (הסרה ⇒ inherited_optout, הבטחה, מחלוקת, טענת תשלום) עוברים איתה; SMS נכנס אחרי הפיצול (שני לקוחות
באותו טלפון) ⇒ מגיע ללקוח עם החשבונית, «הסר» מסיר את שניהם.
רכיב: app/restore_guard.py → `ledger_apply` (+ app/service.py → `lift_wrong_number_optout` שלא נרשם ביומן).
"""
from __future__ import annotations

from dataclasses import replace
from datetime import timedelta

from tests.test_mgr579_restore_paid_marks import _noop, _restore


def _stranger(fake_gi, clock, lift):
    def f(s):
        s.s = replace(s.s, trial_start=(s.clock().date() - timedelta(days=5)).isoformat())
        s.inbound("sms", "050-1234567", "זה לא המספר של דנה")
        fake_gi.docs[0]["client"]["phone"] = "052-1111111"
        clock.now += timedelta(days=1)
        s.sync()
        if lift:
            assert s.lift_wrong_number_optout(1)["opted_out"] == 0
    return f


def test_control_own_optout_survives_restore(svc, clock, tmp_path):
    s2 = _restore(svc, clock, tmp_path, _noop, lambda s: s.inbound("sms", "050-1234567", "הסר אותי"))
    assert s2.db.one("SELECT opted_out FROM customers WHERE id=1")["opted_out"] == 1


def test_control_stranger_without_lift_stays_stopped(svc, fake_gi, clock, tmp_path):
    s2 = _restore(svc, clock, tmp_path, _stranger(fake_gi, clock, lift=False), _noop)
    assert s2.db.one("SELECT opted_out FROM customers WHERE id=1")["opted_out"] == 1


def test_restore_keeps_owner_wrong_number_lift(svc, fake_gi, clock, tmp_path):
    s2 = _restore(svc, clock, tmp_path, _stranger(fake_gi, clock, lift=True), _noop)
    row = s2.db.one("SELECT opted_out, phone FROM customers WHERE id=1")
    assert row["phone"] == "052-1111111"
    assert row["opted_out"] == 0


def test_wn_lift_does_not_override_own_optout_after_lift():
    """גבי backend (14.12): הסרה שאינה wrong_number (או מאוחרת לחידוש) ⇒ נשארת מוסרת."""
    import sqlite3

    from app import restore_guard
    from app.service import CollectService
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE customers(id INTEGER PRIMARY KEY, external_id TEXT, phone TEXT, email TEXT, "
                 "opted_out INT)")
    conn.execute("INSERT INTO customers VALUES(1,'cl1','052-1111111','d@example.com',1)")
    key = restore_guard.customer_key("cl1", 1)
    em = CollectService.addr_hash("email", "d@example.com")
    lift = [{"kind": "cust_wn_lift", "key": key, "at": "2026-11-10T10:00:00"}]
    wn = [{"hash": em, "channel": "email", "reason": "wrong_number", "at": "2026-11-09T10:00:00"}]
    own = [{"hash": em, "channel": "email", "reason": "keyword", "at": "2026-11-09T10:00:00"}]
    late = [{"hash": em, "channel": "email", "reason": "wrong_number", "at": "2026-11-11T10:00:00"}]
    for rows, want in ((own, 1), (late, 1), (wn, 0)):
        conn.execute("UPDATE customers SET opted_out=1")
        restore_guard.wn_lifts_apply(conn, lift, rows)
        assert conn.execute("SELECT opted_out FROM customers").fetchone()[0] == want, rows
