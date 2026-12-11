"""מנהל 771 (ℹ️ של 736): מייל «השם נחסם» שדולג כי אין כתובת תשובות — נשלח כשהכתובת נוספת.

לפני: עסק בלי כתובת תשובות קיבל כרטיס בלבד (`name_blocked_email_skipped`); גם אחרי שהוסיף כתובת המייל לא יצא,
כי הכרטיס כבר קיים והניסיון החוזר של 736 טיפל רק בכשל ספק ⇒ מי שלא נכנס למערכת לא ידע שהגבייה נעצרה.
עכשיו: בתכנון הראשון שבו יש כתובת תקינה וערוץ מייל, והכרטיס עדיין פתוח — המייל יוצא פעם אחת.
"""
import dataclasses
import json
from datetime import timedelta

import pytest

from app.config import load_settings
from app.db import DB
from app.integrations.base import IntegrationError
from app.service import NAME_BLOCK_CARD, NAME_BLOCK_EMAIL_MAX_TRIES, CollectService

BAD = "פיצה noga.live"
GOOD = "סטודיו מאיר"
OWNER = "owner@studio.example"
ENV = {"BUSINESS_NAME": GOOD, "SMS_SENDER_ID": "StudioMeir",
       "PAYMENT_LINK": "https://www.greeninvoice.co.il/pay/studio", "PUBLIC_BASE_URL": "https://gabi.example",
       "SMS_WEBHOOK_KEY": "whk-test", "EMAIL_REPLY_TO": OWNER, "EMAIL_WEBHOOK_KEY": "ewk-test",
       "REAL_DATA_ALLOWED": "1"}


def _set_name(svc, name):
    svc.db.x("INSERT OR REPLACE INTO business_settings(key,value,updated_at) VALUES(?,?,?)",
             ("business_name", json.dumps(name, ensure_ascii=False), "2026-11-01T00:00:00"))


def _n(svc, action):
    return len(svc.db.q("SELECT 1 FROM audit WHERE action=?", (action,)))


def _mails(svc):
    return [m for m in svc.sender.sent if m.get("audience") == "owner"
            and "ההודעות ללקוחות נעצרו" in json.dumps(m, ensure_ascii=False, default=str)]


def _addr(svc, value):
    svc.s = dataclasses.replace(svc.s, email_reply_to=value)


def _start(gi_client, clock, addr=""):
    """שם פסול + אין כתובת תשובות ⇒ כרטיס, והמייל דולג."""
    db = DB(":memory:")
    svc = CollectService(load_settings(ENV), db, gi=gi_client, clock=clock)
    _set_name(svc, BAD)
    svc = CollectService(load_settings(ENV), db, gi=gi_client, clock=clock)
    _addr(svc, addr)
    svc.sync()
    svc.plan()
    assert _n(svc, "name_blocked_email_skipped") == 1 and not _mails(svc)
    return svc


def test_address_added_sends_the_mail_on_next_plan_same_day(gi_client, clock):
    svc = _start(gi_client, clock)
    _addr(svc, OWNER)
    svc.plan()                                   # אותו יום — לא היה ניסיון, אין סיבה לחכות
    mails = _mails(svc)
    assert len(mails) == 1 and _n(svc, "name_blocked_email_sent") == 1
    assert OWNER in json.dumps(mails[0], ensure_ascii=False, default=str)
    assert BAD not in json.dumps(mails[0], ensure_ascii=False, default=str)


def test_sent_once_only(gi_client, clock):
    svc = _start(gi_client, clock)
    _addr(svc, OWNER)
    for _ in range(4):
        svc.plan()
        clock.now += timedelta(days=1)
    assert len(_mails(svc)) == 1 and _n(svc, "name_blocked_email_sent") == 1
    assert _n(svc, "name_blocked_email_skipped") == 1


@pytest.mark.parametrize("still_bad", ["", "not-an-address", "   "])
def test_still_no_valid_address_stays_silent(gi_client, clock, still_bad):
    svc = _start(gi_client, clock)
    _addr(svc, still_bad)
    for _ in range(3):
        clock.now += timedelta(days=1)
        svc.plan()
    assert not _mails(svc) and _n(svc, "name_blocked_email_skipped") == 1
    assert _n(svc, "name_blocked_email_failed") == 0


def test_invalid_address_at_start_then_fixed(gi_client, clock):
    svc = _start(gi_client, clock, addr="not-an-address")
    _addr(svc, OWNER)
    svc.plan()
    assert len(_mails(svc)) == 1


def test_manual_done_before_address_added_sends_nothing(gi_client, clock):
    svc = _start(gi_client, clock)
    svc.db.x("UPDATE messages SET needs_owner=0 WHERE intent=?", (NAME_BLOCK_CARD,))
    _addr(svc, OWNER)
    clock.now += timedelta(days=1)
    svc.plan()
    assert not _mails(svc) and _n(svc, "name_blocked_email_sent") == 0


def test_name_fixed_before_address_added_sends_nothing(gi_client, clock):
    svc = _start(gi_client, clock)
    _set_name(svc, GOOD)
    svc = CollectService(load_settings(ENV), svc.db, gi=gi_client, clock=clock)
    svc.plan()
    assert not _mails(svc) and _n(svc, "name_blocked_email_sent") == 0


def test_no_email_channel_then_channel_returns(gi_client, clock):
    db = DB(":memory:")
    svc = CollectService(load_settings(ENV), db, gi=gi_client, clock=clock)
    _set_name(svc, BAD)
    svc = CollectService(load_settings(ENV), db, gi=gi_client, clock=clock)
    adapter = svc.sender.email
    svc.sender.email = None
    svc.sync()
    svc.plan()
    svc.plan()
    rows = svc.db.q("SELECT detail FROM audit WHERE action='name_blocked_email_skipped'")
    assert len(rows) == 1 and "no_email_channel" in rows[0]["detail"] and not _mails(svc)
    svc.sender.email = adapter
    svc.plan()
    assert len(_mails(svc)) == 1


def test_provider_failure_after_address_added_enters_daily_retry(gi_client, clock):
    """הכתובת נוספה אבל הספק נפל ⇒ מסלול 736: פעם ביום, עד התקרה, ואז נשלח כשהספק חוזר."""
    svc = _start(gi_client, clock)
    real, calls, down = svc.sender.send_owner, [], [True]

    def flaky(msg):
        calls.append(1)
        if down[0]:
            raise IntegrationError("provider 503")
        return real(msg)

    svc.sender.send_owner = flaky
    _addr(svc, OWNER)
    svc.plan()
    svc.plan()                                   # אותו יום ⇒ ניסיון אחד בלבד
    assert len(calls) == 1 and _n(svc, "name_blocked_email_failed") == 1
    clock.now += timedelta(days=1)
    svc.plan()
    assert len(calls) == 2
    down[0] = False
    clock.now += timedelta(days=1)
    svc.plan()
    assert len(calls) == 3 and len(_mails(svc)) == 1
    assert NAME_BLOCK_EMAIL_MAX_TRIES > 3


def test_address_removed_again_after_failure_does_not_loop(gi_client, clock):
    """כשל ספק ⇒ הכתובת נמחקה ⇒ ניסיון חוזר רושם «דולג» פעם אחת, ואז שקט עד שהכתובת חוזרת."""
    svc = _start(gi_client, clock)
    real = svc.sender.send_owner

    def boom(msg):
        raise IntegrationError("provider 503")

    svc.sender.send_owner = boom
    _addr(svc, OWNER)
    svc.plan()
    assert _n(svc, "name_blocked_email_failed") == 1
    _addr(svc, "")
    for _ in range(3):
        clock.now += timedelta(days=1)
        svc.plan()
    assert _n(svc, "name_blocked_email_skipped") == 2 and _n(svc, "name_blocked_email_failed") == 1
    svc.sender.send_owner = real
    _addr(svc, OWNER)
    svc.plan()
    assert len(_mails(svc)) == 1
