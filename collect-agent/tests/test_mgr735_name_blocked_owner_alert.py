"""מנהל 735 («הבא» 1א של 734): התראה יזומה לבעל העסק כששם העסק שלו נחסם.

אחרי 734 שם עסק שמור שנכשל בבדיקות של היום עוצר את כל ההודעות ללקוחות — אבל בעל העסק ראה את זה רק אם נכנס
ופתח תזכורת. עכשיו: כרטיס «דורש טיפול שלך» אחד + מייל אחד (לכתובת התשובות), בלי השם הפסול ובלי פרטי לקוח;
נסגר לבד כשהשם מתוקן; חסימה חוזרת מתריעה שוב.
"""
import dataclasses
import json
import re
from pathlib import Path

import pytest

from app.config import load_settings
from app.db import DB
from app.service import NAME_BLOCK_CARD, CollectService

ROOT = Path(__file__).resolve().parent.parent
BAD = "פיצה noga.live"
GOOD = "סטודיו מאיר"
ENV = {"BUSINESS_NAME": GOOD, "SMS_SENDER_ID": "StudioMeir",
       "PAYMENT_LINK": "https://www.greeninvoice.co.il/pay/studio", "PUBLIC_BASE_URL": "https://gabi.example",
       "SMS_WEBHOOK_KEY": "whk-test", "EMAIL_REPLY_TO": "owner@studio.example", "EMAIL_WEBHOOK_KEY": "ewk-test",
       "REAL_DATA_ALLOWED": "1"}


def _svc(gi_client, clock, name=BAD, env=None):
    db = DB(":memory:")
    if name is not None:
        db.x("INSERT INTO business_settings(key,value,updated_at) VALUES(?,?,?)",
             ("business_name", json.dumps(name, ensure_ascii=False), "2026-11-01T00:00:00"))
    return CollectService(load_settings(ENV | (env or {})), db, gi=gi_client, clock=clock)


def _cards(svc, open_only=True):
    return svc.db.q("SELECT * FROM messages WHERE intent=? AND needs_owner>=?",
                    (NAME_BLOCK_CARD, 1 if open_only else 0))


def _owner_mails(svc):
    """רק מייל «השם נחסם» (תיקון השם בהגדרות שולח גם את מייל «הגדרות רגישות שונו» — לא שלנו)."""
    return [m for m in svc.sender.sent if m.get("audience") == "owner" and "שם העסק" in str(m.get("subject") or m)
            and "ההודעות ללקוחות נעצרו" in json.dumps(m, ensure_ascii=False, default=str)]


def _audits(svc, action):
    return svc.db.q("SELECT * FROM audit WHERE action=?", (action,))


def test_blocked_name_opens_one_card_and_one_owner_email(gi_client, clock):
    svc = _svc(gi_client, clock)
    svc.sync()
    svc.plan()
    cards = _cards(svc)
    assert len(cards) == 1
    c = cards[0]
    assert c["customer_id"] is None and c["direction"] == "system" and c["channel"] == "owner"
    assert "שם העסק" in c["body"] and "הגדרות" in c["body"]
    mails = _owner_mails(svc)
    assert len(mails) == 1 and mails[0]["channel"] == "email" and mails[0]["to"] == "owner@studio.example"
    assert "https://gabi.example/app/" in mails[0]["body"]
    assert len(svc.sender.sent) == 1            # שום דבר ללקוחות
    assert len(_audits(svc, "name_blocked_email_sent")) == 1


@pytest.mark.parametrize("name", [BAD, "noga.club", "A.B.Group", "בנק לאומי גבייה"])
def test_card_and_email_never_quote_the_bad_name_or_customers(gi_client, clock, name):
    svc = _svc(gi_client, clock, name)
    if svc.s.business_name != name:
        pytest.skip("השם נזרק כבר בטעינה")
    svc.sync()
    svc.plan()
    blob = json.dumps([dict(c) for c in _cards(svc)] + _owner_mails(svc), ensure_ascii=False, default=str)
    assert _cards(svc) and name not in blob
    for cust in svc.db.q("SELECT name, phone, email FROM customers"):
        for v in (cust["name"], cust["phone"], cust["email"]):
            assert not v or v not in blob


def test_repeated_plans_do_not_repeat_card_or_email(gi_client, clock):
    svc = _svc(gi_client, clock)
    svc.sync()
    for _ in range(5):
        svc.plan()
        svc.dispatch()
    assert len(_cards(svc, open_only=False)) == 1 and len(_owner_mails(svc)) == 1


def test_manual_done_does_not_bring_the_card_back(gi_client, clock):
    svc = _svc(gi_client, clock)
    svc.sync()
    svc.plan()
    svc.owner_message_done(_cards(svc)[0]["id"])
    svc.plan()
    assert not _cards(svc) and len(_cards(svc, open_only=False)) == 1 and len(_owner_mails(svc)) == 1
    assert svc.business_name_blocked()          # החסימה עצמה לא השתחררה


def test_fixing_the_name_in_settings_closes_the_card(gi_client, clock):
    svc = _svc(gi_client, clock)
    svc.sync()
    svc.plan()
    assert _cards(svc)
    svc.update_settings({"business_name": GOOD}, actor="owner")
    assert not _cards(svc) and svc.business_name_blocked() is None
    assert len(_audits(svc, "business_name_blocked_notice_resolved")) == 1
    svc.plan()
    assert not _cards(svc) and len(_owner_mails(svc)) == 1


def test_fixing_the_name_in_env_closes_the_card_on_next_plan(gi_client, clock):
    svc = _svc(gi_client, clock, name=None, env={"BUSINESS_NAME": BAD})
    svc.sync()
    svc.plan()
    assert _cards(svc)
    svc.s = dataclasses.replace(svc.s, business_name=GOOD)
    svc.plan()
    assert not _cards(svc)


def test_same_bad_name_returning_alerts_again(gi_client, clock):
    svc = _svc(gi_client, clock, name=None, env={"BUSINESS_NAME": BAD})
    svc.sync()
    svc.plan()
    svc.s = dataclasses.replace(svc.s, business_name=GOOD)
    svc.plan()
    svc.s = dataclasses.replace(svc.s, business_name=BAD)
    svc.plan()
    assert len(_cards(svc)) == 1 and len(_cards(svc, open_only=False)) == 2 and len(_owner_mails(svc)) == 2


def test_card_resolved_even_if_it_was_already_marked_done(gi_client, clock):
    svc = _svc(gi_client, clock, name=None, env={"BUSINESS_NAME": BAD})
    svc.sync()
    svc.plan()
    svc.owner_message_done(_cards(svc)[0]["id"])
    svc.s = dataclasses.replace(svc.s, business_name=GOOD)
    svc.plan()
    svc.s = dataclasses.replace(svc.s, business_name=BAD)
    svc.plan()                                  # המפתח שוחרר ⇒ מתריע שוב
    assert len(_cards(svc)) == 1


def test_valid_name_creates_nothing(gi_client, clock):
    svc = _svc(gi_client, clock, name=GOOD)
    svc.sync()
    svc.plan()
    assert not _cards(svc, open_only=False) and not _owner_mails(svc)
    assert not _audits(svc, "business_name_blocked_notice")


def test_no_owner_address_card_only_and_audit(gi_client, clock):
    svc = _svc(gi_client, clock)
    svc.s = dataclasses.replace(svc.s, email_reply_to="")
    svc.sync()
    svc.plan()
    assert len(_cards(svc)) == 1 and not svc.sender.sent
    skipped = _audits(svc, "name_blocked_email_skipped")
    assert len(skipped) == 1 and "no_owner_address" in skipped[0]["detail"]


def test_card_appears_in_owner_notices_feed(gi_client, clock):
    svc = _svc(gi_client, clock)
    svc.sync()
    svc.plan()
    assert NAME_BLOCK_CARD in json.dumps(svc.dashboard(), ensure_ascii=False, default=str) or \
        any(m["intent"] == NAME_BLOCK_CARD for m in svc.db.q("SELECT intent FROM messages WHERE needs_owner=1"))


def test_both_frontends_label_the_card():
    web = (ROOT / "web/src/lib/notices.ts").read_text(encoding="utf-8")
    ui = (ROOT / "app/ui.html").read_text(encoding="utf-8")
    assert re.search(r"business_name_blocked:\s*\{[^}]*tone: 'warn'", web)
    assert '"business_name_blocked":{' in ui
    title = "שם העסק נחסם — ההודעות ללקוחות נעצרו עד שתתקנו אותו בהגדרות"
    assert title in web and title in ui


def test_from_display_name_is_dropped_only_for_this_mail(gi_client, clock):
    svc = _svc(gi_client, clock)
    svc.sync()
    svc.plan()
    frm = _owner_mails(svc)[0]["request"]["headers"]["From"]
    assert BAD not in frm and "noga.live" not in frm and "@" in frm
    assert svc.sender.email.from_name == BAD     # הוחזר — מיילים אחרים לא השתנו
