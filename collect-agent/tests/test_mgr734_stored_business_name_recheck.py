"""מנהל 734 (ℹ️ של 733): שם עסק שכבר שמור — או שהגיע מ-BUSINESS_NAME בסביבה — נבדק מחדש לפני כל הודעה יוצאת.

נמדד לפני התיקון: שם שנשמר לפני 733 («פיצה noga.live») המשיך לפתוח כל SMS («פיצה noga.live: שלום דנה…») —
הבדיקה רצה רק ברגע השמירה בהגדרות, ושם מהסביבה לא עבר אותה אף פעם.
"""
import dataclasses
import json

import pytest

from app import settings_api
from app.config import load_settings
from app.db import DB
from app.service import HARD_BLOCKS, NAME_BLOCK, CollectService

BAD = "פיצה noga.live"
ENV = {"BUSINESS_NAME": "סטודיו מאיר", "SMS_SENDER_ID": "StudioMeir",
       "PAYMENT_LINK": "https://www.greeninvoice.co.il/pay/studio", "PUBLIC_BASE_URL": "https://gabi.example",
       "SMS_WEBHOOK_KEY": "whk-test", "EMAIL_REPLY_TO": "owner@studio.example", "EMAIL_WEBHOOK_KEY": "ewk-test",
       "REAL_DATA_ALLOWED": "1"}


def _svc_with_stored_name(gi_client, clock, name=BAD):
    db = DB(":memory:")
    db.x("INSERT INTO business_settings(key,value,updated_at) VALUES(?,?,?)",
         ("business_name", json.dumps(name, ensure_ascii=False), "2026-11-01T00:00:00"))
    return CollectService(load_settings(ENV), db, gi=gi_client, clock=clock)


def _reminders(svc):
    return svc.db.q("SELECT * FROM reminders ORDER BY id")


def _outgoing(svc):
    return [m for m in svc.db.q("SELECT * FROM messages WHERE direction='out'")]


def _to_customers(svc):
    """מנהל 735: המייל החד-פעמי לבעל העסק («השם נחסם») אינו פנייה ללקוח."""
    return [m for m in svc.sender.sent if m.get("audience") != "owner"]


def _turn_bad(svc, name=BAD):
    svc.s = dataclasses.replace(svc.s, business_name=name)


# ---------- שם שמור / שם מהסביבה ----------

def test_name_block_is_a_hard_block():
    assert NAME_BLOCK in HARD_BLOCKS


@pytest.mark.parametrize("via", ["db", "env"])
def test_stored_bad_name_blocks_new_reminders(gi_client, clock, via):
    if via == "db":
        svc = _svc_with_stored_name(gi_client, clock)
    else:
        svc = CollectService(load_settings(ENV | {"BUSINESS_NAME": BAD}), DB(":memory:"), gi=gi_client, clock=clock)
    assert svc.s.business_name == BAD and svc.business_name_blocked()
    svc.sync()
    svc.plan()
    rows = _reminders(svc)
    assert rows
    for r in rows:
        assert r["block_reason"] == NAME_BLOCK and BAD not in (r["body"] or "") and BAD not in (r["payload"] or "")
        with pytest.raises(ValueError):
            svc.approve(r["id"])
    assert svc.dispatch() == [] and not _to_customers(svc) and not _outgoing(svc)


@pytest.mark.parametrize("name", ["noga.club", "A.B.Group", "סטודיו =?utf-8?q?evil?=", "בנק לאומי גבייה",
                                  "https://evil.example", "סטודיו" + chr(0x202e) + "מאיר"])
def test_other_names_the_settings_reject_are_blocked_too(gi_client, clock, name):
    svc = _svc_with_stored_name(gi_client, clock, name)
    if svc.s.business_name != name:      # נזרק כבר בטעינה ⇒ ברירת המחדל מהסביבה
        assert svc.business_name_blocked() is None
        return
    assert svc.business_name_blocked()
    svc.sync()
    svc.plan()
    assert all(r["block_reason"] == NAME_BLOCK for r in _reminders(svc))
    assert svc.dispatch() == [] and not _to_customers(svc)


# ---------- תזכורת שנבנתה כשהשם עוד התקבל ----------

def test_pending_reminder_built_under_old_name_cannot_be_approved(svc):
    svc.sync()
    svc.plan()
    rid = _reminders(svc)[0]["id"]
    _turn_bad(svc)
    with pytest.raises(ValueError, match="שם העסק"):
        svc.approve(rid)
    assert svc.db.one("SELECT status FROM reminders WHERE id=?", (rid,))["status"] == "pending_approval"


def test_approved_reminder_built_under_old_name_is_not_sent(svc):
    svc.sync()
    svc.plan()
    ids = [r["id"] for r in _reminders(svc)]
    for i in ids:
        svc.approve(i)
    _turn_bad(svc)
    svc.plan()                                   # התכנון לא משחרר כלום כל עוד השם פסול
    assert svc.dispatch() == [] and not _to_customers(svc) and not _outgoing(svc)
    for r in _reminders(svc):
        assert (r["status"], r["block_reason"]) == ("pending_approval", NAME_BLOCK)
        with pytest.raises(ValueError):
            svc.approve(r["id"])


# ---------- שער השליחה היחיד: תשובות והצעות פריסה ----------

def test_gate_stops_replies_when_name_is_bad(svc):
    svc.sync()
    cust = svc.db.one("SELECT * FROM customers WHERE phone IS NOT NULL")
    assert svc.gate(cust, "sms", cust["phone"]) is None
    _turn_bad(svc)
    assert svc.gate(cust, "sms", cust["phone"]) == "business_name"
    assert svc.gate(cust, "email", cust["email"] or "a@b.example") == "business_name"
    assert svc._reply(cust, "sms", "תודה, קיבלנו", svc.clock()) is None
    assert not _to_customers(svc)


def test_crisis_message_is_not_held_by_the_name(svc):
    svc.sync()
    cust = svc.db.one("SELECT * FROM customers WHERE phone IS NOT NULL")
    _turn_bad(svc)
    assert svc.gate(cust, "sms", cust["phone"], crisis=True) is None


def test_gate_reason_has_owner_wording():
    from app.inbox import _GATE_HE
    assert "שם העסק" in _GATE_HE["business_name"]


# ---------- אין שינוי לשמות תקינים ----------

@pytest.mark.parametrize("name", ["סטודיו מאיר", "העסק שלי", "Dr.Cohen", "קפה 24.7", "A.B. Group",
                                  "מבצע 50% הנחה"])      # האחרון «פרסומי» — שער האישור החד-פעמי (565), לא כאן
def test_valid_names_are_not_blocked(name):
    assert settings_api.business_name_error(name) is None


def test_default_service_sends_as_before(svc):
    assert svc.business_name_blocked() is None
    svc.sync()
    svc.plan()
    for r in _reminders(svc):
        assert r["block_reason"] is None
        svc.approve(r["id"])
    assert svc.dispatch() and svc.sender.sent


def test_non_string_name_is_an_error():
    assert settings_api.business_name_error(None)


# ---------- תיקון השם משחרר ----------

def test_fixing_the_name_in_settings_releases_sending(gi_client, clock):
    svc = _svc_with_stored_name(gi_client, clock)
    svc.sync()
    svc.plan()
    assert all(r["block_reason"] == NAME_BLOCK for r in _reminders(svc))
    svc.plan()
    assert all((r["status"], r["block_reason"]) == ("pending_approval", NAME_BLOCK) for r in _reminders(svc))
    svc.update_settings({"business_name": "פיצה נועה"})
    assert svc.business_name_blocked() is None
    svc.sync()
    svc.plan()
    rows = [r for r in _reminders(svc) if r["status"] == "pending_approval"]
    assert rows and all(r["block_reason"] is None and "פיצה נועה" in r["body"] for r in rows)
    for r in rows:
        svc.approve(r["id"])
    assert svc.dispatch()
    # ההודעה לבעל העסק על שינוי השם («פיצה noga.live» ⇒ «פיצה נועה») מצטטת את השם הישן — היא לא יוצאת ללקוח
    hits = [json.dumps(x, ensure_ascii=False) for x in svc.sender.sent
            if x.get("audience") != "owner" and "noga.live" in json.dumps(x, ensure_ascii=False)]
    assert not hits, hits[0][:600]


def test_fixing_the_name_in_the_environment_releases_on_next_plan(gi_client, clock):
    db = DB(":memory:")
    svc = CollectService(load_settings(ENV | {"BUSINESS_NAME": BAD}), db, gi=gi_client, clock=clock)
    svc.sync()
    svc.plan()
    assert all(r["block_reason"] == NAME_BLOCK for r in _reminders(svc))
    svc = CollectService(load_settings(ENV), db, gi=gi_client, clock=clock)      # הפעלה מחדש עם שם תקין
    svc.plan()
    rows = _reminders(svc)
    assert rows and all((r["status"], r["block_reason"]) == ("pending_approval", None) and "סטודיו מאיר" in r["body"]
                        for r in rows)


def test_other_compliance_blocks_are_not_released_by_the_name(svc):
    svc.sync()
    svc.plan()
    rid = _reminders(svc)[0]["id"]
    svc.db.x("UPDATE reminders SET block_reason='compliance' WHERE id=?", (rid,))
    assert svc._release_name_blocks() == 0
    assert svc.db.one("SELECT status FROM reminders WHERE id=?", (rid,))["status"] == "pending_approval"


def test_block_reason_has_labels_on_every_surface():
    from pathlib import Path
    root = Path(__file__).resolve().parent.parent
    assert NAME_BLOCK in (root / "app/ui.html").read_text(encoding="utf-8").split("const HARD=")[1].split(";")[0]
    assert f"{NAME_BLOCK}:" in (root / "app/ui.html").read_text(encoding="utf-8")
    assert f"{NAME_BLOCK}:" in (root / "web/src/api.ts").read_text(encoding="utf-8")
