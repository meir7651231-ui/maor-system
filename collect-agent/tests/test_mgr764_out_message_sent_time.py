"""מנהל 764 (מבקר 506 · KKKKKKKKKK 🟠): הודעה יוצאת נרשמה ב-`messages.created_at` עם `now` של **תחילת** ריצת
ה-dispatch, וכשל ספק נרשם ב-audit בשעון האמיתי. בריצה שנמשכת: כשל רגעי ב-10:00:20, SMS מוצלח ב-10:00:40 שנרשם
10:00:00 ⇒ `sms_outage` («כשלים מאז ה-SMS האחרון שיצא») לא נסגרה, והריצה הבאה שלחה לבעל העסק כרטיס + מייל
«ה-SMS לא יוצאים» אחרי שליחה שהצליחה. עכשיו `_log_out` רושם את רגע השליחה (לעולם לא לפני `now`)."""
from __future__ import annotations

from datetime import timedelta

from app.integrations import IntegrationError
from app.service import _dt
from tests.test_critic_round422_sms_outage import _trial


def _approved(svc, fake_gi):
    for d in fake_gi.docs:
        d["client"]["emails"] = []          # SMS בלבד
    _trial(svc)
    svc.sync()
    svc.plan()
    for r in svc.db.q("SELECT id FROM reminders"):
        svc.approve(r["id"])


def _slow_sender(svc, clock, fail_first: bool, step=timedelta(seconds=20)):
    real = svc.sender.send
    st = {"n": 0}

    def send(msg):
        clock.now += step                    # כל שליחה לוקחת זמן (רענון מהמקור + רשת)
        if msg.channel == "sms":
            st["n"] += 1
            if fail_first and st["n"] == 1:  # כשל רגעי של שני הספקים — רק בשליחה הראשונה
                e = IntegrationError("019 down; inforu down")
                e.sms_provider_outage = True
                raise e
        return real(msg)
    svc.sender.send = send


def test_success_after_failure_in_same_run_no_outage_alert(svc, fake_gi, clock):
    """המקרה של המבקר, כלשונו."""
    _approved(svc, fake_gi)
    _slow_sender(svc, clock, fail_first=True)
    out = svc.dispatch()
    assert len(out) == 1                     # בקרה: SMS אחד יצא בהצלחה אחרי הכשל
    assert svc.sms_outage() is None          # ה-SMS שיצא אחרי הכשל סוגר את ההשבתה מיד
    fake_gi.docs[0]["status"] = 2            # הלקוח שנכשל שילם ⇒ אין עוד מה לשלוח
    clock.now += timedelta(hours=2)
    svc.sync()
    svc.dispatch()
    cards = svc.db.q("SELECT body FROM messages WHERE intent='sms_outage' AND needs_owner=1")
    assert cards == [], cards[0]["body"]


def test_out_message_is_stamped_at_send_time(svc, fake_gi, clock):
    _approved(svc, fake_gi)
    start = clock()
    _slow_sender(svc, clock, fail_first=False)
    assert len(svc.dispatch()) == 2
    stamps = [_dt(m["created_at"]) for m in
              svc.db.q("SELECT created_at FROM messages WHERE direction='out' AND channel='sms' ORDER BY id")]
    assert stamps == [start + timedelta(seconds=20), start + timedelta(seconds=40)]


def test_stamp_never_precedes_run_start(svc, fake_gi, clock):
    """שעון שזז אחורה באמצע ריצה (תיקון NTP) ⇒ החותמת לא יורדת מתחת לתחילת הריצה."""
    _approved(svc, fake_gi)
    start = clock()
    _slow_sender(svc, clock, fail_first=False, step=timedelta(seconds=-30))
    assert svc.dispatch()
    for m in svc.db.q("SELECT created_at FROM messages WHERE direction='out' AND channel='sms'"):
        assert _dt(m["created_at"]) == start


def test_failure_after_last_success_still_counts(svc, fake_gi, clock):
    """הכיוון ההפוך נשמר: SMS יצא, ואחריו כשל ספק ⇒ ההשבתה פעילה."""
    _approved(svc, fake_gi)
    real = svc.sender.send
    st = {"n": 0}

    def send(msg):
        clock.now += timedelta(seconds=20)
        if msg.channel == "sms":
            st["n"] += 1
            if st["n"] == 2:
                e = IntegrationError("019 down; inforu down")
                e.sms_provider_outage = True
                raise e
        return real(msg)
    svc.sender.send = send
    assert len(svc.dispatch()) == 1
    o = svc.sms_outage()
    assert o is not None and o["failures"] == 1
