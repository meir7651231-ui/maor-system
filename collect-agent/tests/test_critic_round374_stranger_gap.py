"""מבקר סבב 374: תקיפת מנהל 580 (PPPP — «שולם» ממתין לחשבונית שנוצרה אחרי הגיבוי) + מנהל 581 (OOOO — פער 7 ימים).

נבדק [מאומת]:
  ✓ 580 PPPP: סימון על חשבונית שנקלטה אחרי הגיבוי ⇒ שחזור ⇒ «ממתין לסנכרון» (restore_paid_pending, גיבוב) ⇒ הסנכרון
    יוצר אותה סגורה, בלי תזכורת; סימון+ביטול אחרי הגיבוי ⇒ לא ממתין; נצרך פעם אחת (בדיקות 580 + 373).
    ℹ️ ממתין שהמקור לא מחזיר לעולם (נמחקה במקור) נשאר בטבלה; ב-CSV, מספר שחוזר בשנה הבאה עם אותו external_id
    ייסגר כ«שולם» — נדיר (ב-API ה-id ייחודי).
  ✓ 581 OOOO: «שילמתי אתמול» של הלקוחה מלפני 60 יום נשאר גלוי (בדיקות 581 + 373).
  🟡 QQQQ · app/service.py → customer_data_export (STRANGER_CHAIN_GAP_DAYS=7 של 581): הכיוון ההפוך — זר שכתב
    «אפשר בשלושה תשלומים? רונית, 054-7777777» ואחרי **10 ימים** (תזכורת נוספת) ענה «מספר שגוי» ⇒ ההודעה הראשונה שלו,
    עם שם וטלפון של צד שלישי, **גלויה** בייצוא העיון של דנה. חלון זמן לבדו לא מבדיל בין OOOO (הלקוחה, 60 יום) ל-QQQQ
    (הזר, 10 ימים). הצעה: אות מתוכן/זרימה במקום זמן — למשל לעצור רק בהודעה שבעל העסק/המערכת כבר שייכו ללקוחה
    (טענת תשלום שאושרה, הבטחה שאושרה, תשובה שבעל העסק אישר בשמה), ואחרת להסתיר + כרטיס «בדקו ידנית לפני מסירת העיון».
  ✓ תחום: מקביליות בעל העסק + עובד/ת (API, 4 threads) — «שולם» על אותה חשבונית ⇒ בדיוק 200 אחד + 3×409; «בטל סימון» ×3 ⇒
    200 אחד; «נגבה» 1,200 ₪ בלי כפילות; 5 סבבים ⇒ 10 רשומות audit (5+5).
"""
from __future__ import annotations

import contextlib
from datetime import timedelta

import pytest

from tests.test_critic_round344_team_concurrency import _api


@pytest.mark.xfail(strict=True, reason="QQQQ: הודעת זר 10 ימים לפני «מספר שגוי» גלויה בעיון של הלקוחה")
def test_stranger_message_10_days_before_masked(svc, clock):
    svc.sync()
    for r in svc.plan():
        svc.approve(r, confirm_open=True)
    svc.dispatch()
    svc.inbound("sms", "050-1234567", "אפשר בשלושה תשלומים? רונית, 054-7777777")
    clock.now += timedelta(days=10)
    svc.sync()
    for r in svc.plan():
        with contextlib.suppress(Exception):   # טיוטה שלא דורשת אישור
            svc.approve(r, confirm_open=True)
    svc.dispatch()
    svc.inbound("sms", "050-1234567", "תפסיקו! מספר שגוי")
    cid = svc.db.one("SELECT id FROM customers WHERE external_id='cl1'")["id"]
    bodies = [m["body"] or "" for m in svc.customer_data_export(cid)["messages"]]
    assert not any("054-7777777" in b or "רונית" in b for b in bodies)


def test_concurrent_mark_unmark_single_winner(svc, clock, monkeypatch, fake_gi):
    from concurrent.futures import ThreadPoolExecutor
    api, hdr = _api(svc, clock, monkeypatch)
    o, s = hdr("owner"), hdr("staff")
    iid = svc.db.one("SELECT id FROM invoices WHERE number='1001'")["id"]
    for _ in range(3):
        with ThreadPoolExecutor(4) as ex:
            codes = sorted(f.result().status_code for f in [
                ex.submit(api.post, f"/invoices/{iid}/mark-paid", headers=h) for h in (o, s, o, s)])
        assert codes == [200, 409, 409, 409]
        assert svc.dashboard()["totals"]["collected_agorot"] == 120000
        with ThreadPoolExecutor(3) as ex:
            ucodes = sorted(f.result().status_code for f in [
                ex.submit(api.post, f"/invoices/{iid}/unmark-paid", headers=o) for _ in range(3)])
        assert ucodes == [200, 409, 409]
