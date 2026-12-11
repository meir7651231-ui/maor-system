"""מנהל 736 («הבא» 1א של 735): ניסיון חוזר למייל «השם נחסם» אחרי כשל ספק.

ב-735 כשל ספק במייל לבעל העסק נרשם ב-audit בלבד; הכרטיס כבר קיים ולכן התכנון הבא לא שלח שוב ⇒ עסק שלא נכנס
לא ידע שהגבייה נעצרה. עכשיו: ניסיון חוזר פעם ביום קלנדרי, עד שנשלח או עד NAME_BLOCK_EMAIL_MAX_TRIES ניסיונות.
"""
import dataclasses
import json
from datetime import timedelta

from app.config import load_settings
from app.db import DB
from app.integrations.base import IntegrationError
from app.service import NAME_BLOCK_CARD, NAME_BLOCK_EMAIL_MAX_TRIES, CollectService

BAD = "פיצה noga.live"
GOOD = "סטודיו מאיר"
ENV = {"BUSINESS_NAME": GOOD, "SMS_SENDER_ID": "StudioMeir",
       "PAYMENT_LINK": "https://www.greeninvoice.co.il/pay/studio", "PUBLIC_BASE_URL": "https://gabi.example",
       "SMS_WEBHOOK_KEY": "whk-test", "EMAIL_REPLY_TO": "owner@studio.example", "EMAIL_WEBHOOK_KEY": "ewk-test",
       "REAL_DATA_ALLOWED": "1"}


def _set_name(svc, name):
    svc.db.x("INSERT OR REPLACE INTO business_settings(key,value,updated_at) VALUES(?,?,?)",
             ("business_name", json.dumps(name, ensure_ascii=False), "2026-11-01T00:00:00"))


def _svc(gi_client, clock, name=BAD):
    db = DB(":memory:")
    svc = CollectService(load_settings(ENV), db, gi=gi_client, clock=clock)
    _set_name(svc, name)
    return CollectService(load_settings(ENV), db, gi=gi_client, clock=clock)


class Flaky:
    """עוטף את send_owner: נכשל כל עוד `down`, וסופר ניסיונות."""

    def __init__(self, svc):
        self.real = svc.sender.send_owner
        self.down = True
        self.calls = 0
        svc.sender.send_owner = self

    def __call__(self, msg):
        self.calls += 1
        if self.down:
            raise IntegrationError("provider 503")
        return self.real(msg)


def _n(svc, action):
    return len(svc.db.q("SELECT 1 FROM audit WHERE action=?", (action,)))


def _mails(svc):
    return [m for m in svc.sender.sent if m.get("audience") == "owner"
            and "ההודעות ללקוחות נעצרו" in json.dumps(m, ensure_ascii=False, default=str)]


def _cards(svc):
    return svc.db.q("SELECT * FROM messages WHERE intent=? AND needs_owner=1", (NAME_BLOCK_CARD,))


def _start(gi_client, clock):
    svc = _svc(gi_client, clock)
    f = Flaky(svc)
    svc.sync()
    svc.plan()
    assert f.calls == 1 and _n(svc, "name_blocked_email_failed") == 1 and len(_cards(svc)) == 1
    return svc, f


def test_same_day_plans_do_not_retry(gi_client, clock):
    svc, f = _start(gi_client, clock)
    for _ in range(4):
        svc.plan()
    clock.now += timedelta(hours=5)      # עדיין אותו יום
    svc.plan()
    assert f.calls == 1 and not _mails(svc)


def test_next_day_retries_and_sends_once(gi_client, clock):
    svc, f = _start(gi_client, clock)
    f.down = False
    clock.now += timedelta(days=1)
    svc.plan()
    assert f.calls == 2 and len(_mails(svc)) == 1 and _n(svc, "name_blocked_email_sent") == 1
    for _ in range(5):                   # נשלח ⇒ אין עוד מיילים, גם בימים הבאים
        clock.now += timedelta(days=1)
        svc.plan()
    assert f.calls == 2 and len(_mails(svc)) == 1 and len(_cards(svc)) == 1


def test_one_try_per_day_while_provider_is_down(gi_client, clock):
    svc, f = _start(gi_client, clock)
    for day in range(1, 4):
        clock.now += timedelta(days=1)
        svc.plan()
        svc.plan()
        assert f.calls == 1 + day
    f.down = False
    clock.now += timedelta(days=1)
    svc.plan()
    assert len(_mails(svc)) == 1 and f.calls == 5


def test_gives_up_after_max_tries(gi_client, clock):
    svc, f = _start(gi_client, clock)
    for _ in range(NAME_BLOCK_EMAIL_MAX_TRIES + 5):
        clock.now += timedelta(days=1)
        svc.plan()
    assert f.calls == NAME_BLOCK_EMAIL_MAX_TRIES
    assert _n(svc, "name_blocked_email_failed") == NAME_BLOCK_EMAIL_MAX_TRIES
    assert _n(svc, "name_blocked_email_gave_up") == 1      # נרשם פעם אחת
    assert len(_cards(svc)) == 1 and not _mails(svc)       # הכרטיס נשאר


def test_manual_done_stops_retries(gi_client, clock):
    svc, f = _start(gi_client, clock)
    svc.db.x("UPDATE messages SET needs_owner=0 WHERE intent=?", (NAME_BLOCK_CARD,))
    f.down = False
    clock.now += timedelta(days=1)
    svc.plan()
    assert f.calls == 1 and not _mails(svc)


def test_fixed_name_stops_retries(gi_client, clock):
    svc, f = _start(gi_client, clock)
    _set_name(svc, GOOD)
    svc = CollectService(load_settings(ENV), svc.db, gi=gi_client, clock=clock)
    f2 = Flaky(svc)
    f2.down = False
    clock.now += timedelta(days=1)
    svc.plan()
    assert f2.calls == 0 and not _cards(svc) and not _mails(svc)


def test_skipped_mail_is_not_retried_while_address_is_missing(gi_client, clock):
    """עודכן במנהל 771: כל עוד אין כתובת — שקט (כמו ב-736). כתובת שנוספה ⇒ נשלח: tests/test_mgr771_*."""
    svc = _svc(gi_client, clock)
    svc.s = dataclasses.replace(svc.s, email_reply_to="")
    svc.sync()
    svc.plan()
    assert _n(svc, "name_blocked_email_skipped") == 1
    for _ in range(3):
        clock.now += timedelta(days=1)
        svc.plan()
    assert not svc.sender.sent and _n(svc, "name_blocked_email_skipped") == 1


def test_retry_mail_keeps_735_wording_rules(gi_client, clock):
    svc, f = _start(gi_client, clock)
    f.down = False
    clock.now += timedelta(days=1)
    svc.plan()
    blob = json.dumps(_mails(svc)[0], ensure_ascii=False, default=str)
    assert BAD not in blob and "noga.live" not in blob
    assert svc.sender.email.from_name == BAD               # שם התצוגה הוחזר אחרי הניסיון החוזר


def test_bad_name_returning_after_fix_starts_fresh(gi_client, clock):
    """שם שתוקן וחזר: כשלים ישנים לא נספרים — הכרטיס החדש מקבל מייל משלו ומונה ניסיונות משלו."""
    svc, f = _start(gi_client, clock)
    _set_name(svc, GOOD)
    svc = CollectService(load_settings(ENV), svc.db, gi=gi_client, clock=clock)
    svc.plan()
    _set_name(svc, BAD)
    svc = CollectService(load_settings(ENV), svc.db, gi=gi_client, clock=clock)
    f2 = Flaky(svc)
    svc.plan()
    assert f2.calls == 1 and len(_cards(svc)) == 1
    f2.down = False
    clock.now += timedelta(days=1)
    svc.plan()
    assert f2.calls == 2 and len(_mails(svc)) == 1
