"""מבקר סבב 506 · בסיס `02899d0a`.

KKKKKKKKKK 🟠 · `app/service.py` → `sms_outage` / `_log_out` (dispatch): השבתה = «כשלים מאז ה-SMS האחרון שיצא»,
אבל ההשוואה היא בין `audit.at` (שעון בזמן הכשל) ל-`messages.created_at` של ההצלחה — שנרשם עם `now` של **תחילת**
ריצת dispatch. ריצה שנמשכת (רענון מהמקור לפני כל שליחה): תזכורת 1 נכשלת ב-10:00:20 (019+InforU לרגע),
תזכורת 2 יוצאת בהצלחה ב-10:00:40 — ונרשמת 10:00:00, *לפני* הכשל. אין עוד SMS לשלוח ⇒ ה-dispatch הבא (שעה+)
מכריז «ה-SMS לא יוצאים … ספק ה-SMS וגם ערוץ הגיבוי נכשלים» — כרטיס needs_owner + מייל לבעל העסק — כש-SMS
יצא בהצלחה *אחרי* הכשל היחיד.
הצעה: סדר לפי אירוע ולא לפי חותמות שונות — `created_at` של ההודעה = `self.clock()` בזמן השליחה (או השוואה
לפי rowid/מונה), כך ש-SMS שיצא אחרי כשל סוגר את ההשבתה.
"""
from __future__ import annotations

from datetime import timedelta

import pytest

from app.integrations import IntegrationError
from tests.test_critic_round422_sms_outage import _trial


@pytest.mark.xfail(strict=True, reason="KKKKKKKKKK: SMS שיצא אחרי הכשל נרשם בחותמת תחילת הריצה ⇒ התראת השבתה שקרית")
def test_success_after_failure_in_same_run_no_outage_alert(svc, fake_gi, clock):
    for d in fake_gi.docs:
        d["client"]["emails"] = []          # SMS בלבד
    _trial(svc)
    svc.sync()
    svc.plan()
    for r in svc.db.q("SELECT id FROM reminders"):
        svc.approve(r["id"])
    real = svc.sender.send
    st = {"n": 0}

    def send(msg):
        clock.now += timedelta(seconds=20)   # כל שליחה לוקחת זמן (רענון מהמקור + רשת)
        if msg.channel == "sms":
            st["n"] += 1
            if st["n"] == 1:                 # כשל רגעי של שני הספקים — רק בשליחה הראשונה
                e = IntegrationError("019 down; inforu down")
                e.sms_provider_outage = True
                raise e
        return real(msg)
    svc.sender.send = send
    out = svc.dispatch()
    assert len(out) == 1                     # בקרה: SMS אחד יצא בהצלחה אחרי הכשל
    fake_gi.docs[0]["status"] = 2            # הלקוח שנכשל שילם ⇒ אין עוד מה לשלוח
    clock.now += timedelta(hours=2)
    svc.sync()
    svc.dispatch()
    cards = svc.db.q("SELECT body FROM messages WHERE intent='sms_outage' AND needs_owner=1")
    assert cards == [], cards[0]["body"]
