"""R5/H3 (הכרעת Grok 25.12): סטטוס «שם השולח ב-SMS אומת אצל הספק».

כל עוד השם לא אומת: **שום SMS לא יוצא** (לא 019 ולא InforU — נספר בשכבת התעבורה, MockTransport). ללקוח עם מייל
תקין התזכורת נבנית למייל (fallback אוטומטי, מאשרים כרגיל); בלי מייל — התזכורת ממתינה עם סיבה ברורה + כרטיס אחד
לבעלים (בלי שם ספק — הכרעה 8.12). השם אומת ⇒ ההמתנות משתחררות ונבנות מחדש עם SMS. החלפת שם ⇒ לא מאומת שוב.
האימות לא חשוף לבעל העסק (סימון עצמי היה עוקף את השער) — קונפיג / מוק עד מסמך 019."""
from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient

from app.config import load_settings
from app.db import DB
from app.main import create_app
from app.service import SENDER_CARD, SENDER_FALLBACK, SENDER_UNVERIFIED, CollectService
from tests.conftest import AUTH, OWNER_TOKEN
from tests.test_legal_stop_blocks_all_channels import Net

pytestmark = pytest.mark.sender_unverified   # הכלל האמיתי (conftest פותח את השער לבדיקות הישנות)


@pytest.fixture(autouse=True)
def _verified_at_start(svc):
    svc.mark_sender_verified("StudioMeir")   # נקודת פתיחה: השם של conftest אומת; כל בדיקה מבטלת לפי הצורך


def _env(svc, fake_gi, *, email=True):
    fake_gi.docs[:] = [d for d in fake_gi.docs if d["id"] == "doc1"]
    if not email:
        fake_gi.docs[0]["client"]["emails"] = []
    net = Net()
    net.ok()
    svc.sender = net.sender()
    svc._custom_sender = True   # update_settings לא מחליף את המוק בשולח ברירת המחדל
    api = TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)
    assert api.post("/sync").status_code == 200
    return api, net


def _sms_hits(net, since=0):
    return [h for h in net.hits[since:] if h[0] in ("019", "inforu")]


def _channels(svc, rid):
    return [m["channel"] for m in json.loads(svc._reminder(rid)["payload"])]


def _cards(svc, open_only=True):
    rows = svc.db.q("SELECT body, needs_owner FROM messages WHERE intent=?", (SENDER_CARD,))
    return [r for r in rows if r["needs_owner"] or not open_only]


# ---------------------------------------------------------------- קונפיג
def test_product_default_is_unverified():
    s = load_settings({"SMS_SENDER_ID": "StudioMeir"})
    assert s.sms_sender_verified == ""
    svc = CollectService(s, DB(":memory:"))
    assert svc.sender_verified() is False
    assert svc.settings_view()["business"]["sms_sender_verified"] is False


@pytest.mark.parametrize("flag,expect", [("1", "StudioMeir"), ("true", "StudioMeir"), ("StudioMeir", "StudioMeir"),
                                         ("OldName", "OldName"), ("0", ""), ("", "")])
def test_env_flag(flag, expect):
    s = load_settings({"SMS_SENDER_ID": "StudioMeir", "SMS_SENDER_VERIFIED": flag})
    assert s.sms_sender_verified == expect
    assert CollectService(s, DB(":memory:")).sender_verified() is (expect == "StudioMeir")


def test_empty_sender_is_never_verified():
    s = load_settings({"SMS_SENDER_ID": "", "SMS_SENDER_VERIFIED": "1"})
    assert CollectService(s, DB(":memory:")).sender_verified() is False


def test_owner_cannot_self_verify(svc):
    api = TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)
    svc.mark_sender_verified(None)
    r = api.put("/settings", json={"sms_sender_verified": True})
    assert r.status_code in (400, 422), r.text
    assert svc.sender_verified() is False


def test_rename_unverifies_and_back_reverifies(svc):
    assert svc.sender_verified()
    svc.update_settings({"sms_sender_id": "NewName"})
    assert svc.sender_verified() is False
    assert svc.settings_view()["business"]["sms_sender_verified"] is False
    svc.update_settings({"sms_sender_id": "StudioMeir"})   # השם הישן כבר רשום אצל הספק
    assert svc.sender_verified() is True


def test_verification_survives_restart(svc):
    svc.update_settings({"sms_sender_id": "NewName"})
    svc.mark_sender_verified("NewName")
    again = CollectService(svc.s.__class__(**{**svc.s.__dict__, "sms_sender_verified": ""}), svc.db)
    assert again.s.sms_sender_id == "NewName" and again.sender_verified() is True


def test_gate_blocks_only_sms(svc):
    cust = {"opted_out": 0, "id": 1}
    svc.mark_sender_verified(None)
    assert svc.gate(cust, "sms", "0501234567") == SENDER_UNVERIFIED
    assert svc.gate(cust, "email", "c1@example.com") is None


# ---------------------------------------------------------------- לא מאומת + מייל ⇒ fallback
def test_unverified_with_email_falls_back_to_email(svc, fake_gi, clock):
    api, net = _env(svc, fake_gi)
    svc.mark_sender_verified(None)
    rid, = api.post("/plan").json()["created"]
    assert _channels(svc, rid) == ["email"]
    assert svc._reminder(rid)["block_reason"] == SENDER_FALLBACK
    assert api.post(f"/reminders/{rid}/approve").status_code == 200
    assert len(api.post("/dispatch").json()["sent"]) == 1
    assert _sms_hits(net) == []
    assert [h[1] for h in net.to_customer(0)] == ["c1@example.com"]
    assert _cards(svc) == []        # יש ערוץ — אין מה לבקש מבעל העסק


# ---------------------------------------------------------------- לא מאומת בלי מייל ⇒ המתנה + כרטיס
def test_unverified_without_email_holds_and_cards_owner(svc, fake_gi, clock):
    api, net = _env(svc, fake_gi, email=False)
    svc.mark_sender_verified(None)
    rid, = api.post("/plan").json()["created"]
    r = svc._reminder(rid)
    assert r["block_reason"] == SENDER_UNVERIFIED and _channels(svc, rid) == []
    resp = api.post(f"/reminders/{rid}/approve")
    assert resp.status_code != 200 and "שם השולח" in resp.text
    api.post("/dispatch")
    api.post("/plan")
    assert _sms_hits(net) == [] and net.to_customer(0) == []
    cards = _cards(svc)
    assert len(cards) == 1, cards                          # כרטיס אחד, לא אחד לכל תכנון
    body = cards[0]["body"]
    assert "StudioMeir" in body and "ספק ה-SMS" in body
    assert not any(p in body for p in ("019", "InforU", "inforu"))   # הכרעה 8.12


def test_verify_releases_hold_and_sends_sms(svc, fake_gi, clock):
    api, net = _env(svc, fake_gi, email=False)
    svc.mark_sender_verified(None)
    rid, = api.post("/plan").json()["created"]
    assert svc.mark_sender_verified("StudioMeir") is True
    assert svc._reminder(rid)["status"] == "cancelled"
    assert _cards(svc) == [] and len(_cards(svc, open_only=False)) == 1   # הכרטיס ירד
    rid2, = api.post("/plan").json()["created"]
    assert rid2 == rid and _channels(svc, rid) == ["sms"] and not svc._reminder(rid)["block_reason"]
    assert api.post(f"/reminders/{rid}/approve").status_code == 200
    api.post("/dispatch")
    assert [h[0] for h in _sms_hits(net)] == ["019"]


def test_email_fallback_draft_rebuilt_with_sms_after_verify(svc, fake_gi, clock):
    api, net = _env(svc, fake_gi)
    svc.mark_sender_verified(None)
    rid, = api.post("/plan").json()["created"]
    svc.mark_sender_verified("StudioMeir")
    api.post("/plan")
    assert _channels(svc, rid) == ["sms", "email"]


# ---------------------------------------------------------------- אושרה כ-SMS, ואז השם הוחלף לפני השליחה
def test_approved_sms_and_email_after_rename_sends_only_email(svc, fake_gi, clock):
    """התזכורת אושרה עם שני הערוצים ⇒ חצי המייל (שבעל העסק ראה ואישר) יוצא, ה-SMS לא."""
    api, net = _env(svc, fake_gi)
    rid, = api.post("/plan").json()["created"]
    assert _channels(svc, rid) == ["sms", "email"]
    assert api.post(f"/reminders/{rid}/approve").status_code == 200
    svc.update_settings({"sms_sender_id": "NewName"})       # שם חדש — עוד לא אומת
    mark = net.mark()
    api.post("/dispatch")
    assert _sms_hits(net, mark) == []
    assert [h[1] for h in net.to_customer(mark)] == ["c1@example.com"]
    assert svc._reminder(rid)["status"] == "sent_dry_run"


def test_approved_sms_only_after_rename_is_held_not_sent(svc, fake_gi, clock):
    api, net = _env(svc, fake_gi, email=False)
    rid, = api.post("/plan").json()["created"]
    assert _channels(svc, rid) == ["sms"]
    assert api.post(f"/reminders/{rid}/approve").status_code == 200
    svc.update_settings({"sms_sender_id": "NewName"})
    mark = net.mark()
    api.post("/dispatch")
    assert _sms_hits(net, mark) == [] and net.to_customer(mark) == []
    r = svc._reminder(rid)
    assert r["status"] == "pending_approval" and r["block_reason"] == SENDER_UNVERIFIED
    assert len(_cards(svc)) == 1 and "NewName" in _cards(svc)[0]["body"]
    svc.mark_sender_verified("NewName")                       # אומת ⇒ נבנית מחדש עם SMS, לאישור
    api.post("/plan")
    assert _channels(svc, rid) == ["sms"] and svc._reminder(rid)["status"] == "pending_approval"


def test_approved_sms_only_customer_got_email_later_rebuilt_to_email(svc, fake_gi, clock):
    """אושרה כ-SMS בלבד; בינתיים נוסף מייל ללקוח והשם הוחלף ⇒ נבנית מחדש למייל וחוזרת לאישור (נוסח חדש, ר-12)."""
    api, net = _env(svc, fake_gi, email=False)
    rid, = api.post("/plan").json()["created"]
    assert api.post(f"/reminders/{rid}/approve").status_code == 200
    svc.db.x("UPDATE customers SET email='c1@example.com' WHERE id=1")
    svc.update_settings({"sms_sender_id": "NewName"})
    mark = net.mark()
    api.post("/dispatch")
    assert net.to_customer(mark) == []                        # לא יוצא נוסח שבעל העסק לא ראה
    r = svc._reminder(rid)
    assert r["status"] == "pending_approval" and r["block_reason"] == SENDER_FALLBACK
    assert _channels(svc, rid) == ["email"]


def test_rename_again_replaces_card(svc, fake_gi, clock):
    api, net = _env(svc, fake_gi, email=False)
    svc.update_settings({"sms_sender_id": "NameOne"})
    api.post("/plan")
    assert "NameOne" in _cards(svc)[0]["body"]
    svc.update_settings({"sms_sender_id": "NameTwo"})
    api.post("/plan")
    cards = _cards(svc)
    assert len(cards) == 1 and "NameTwo" in cards[0]["body"]


def test_ui_labels_for_both_reasons():
    """הממשק לא מציג קוד גולמי: ההמתנה = חסימה (BLOCK_LABEL), המעבר למייל = מאשרים כרגיל (REAPPROVE_LABEL)."""
    from pathlib import Path

    from tests.test_block_reason_labels import _labels
    api = (Path(__file__).resolve().parent.parent / "web/src/api.ts").read_text(encoding="utf-8")
    assert SENDER_UNVERIFIED in _labels("BLOCK_LABEL") and SENDER_FALLBACK in _labels("REAPPROVE_LABEL")
    assert not any(p in api.split("sms_sender_unverified")[1][:200] for p in ("019", "InforU"))


def test_golive_blocks_unverified_sender():
    from app import golive
    s = load_settings({"SMS_SENDER_ID": "StudioMeir"})
    assert any("לא אומת" in b for b in golive.real_send_blockers(s))
    s2 = load_settings({"SMS_SENDER_ID": "StudioMeir", "SMS_SENDER_VERIFIED": "1"})
    assert not any("לא אומת" in b for b in golive.real_send_blockers(s2))
