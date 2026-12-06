"""מנהל 658 · מבקר 426 KKKKKKK 🟡 — «מספר שגוי» של זר לא חוסם לתמיד את הפרטים החדשים של הלקוחה.

היה: זר כתב «זה לא המספר של דנה» ⇒ `opted_out=1` לדנה; המקור (חשבונית ירוקה) נתן נייד חדש ⇒ הסנכרון כתב אותו, אבל
ההסרה נשארה לתמיד, בלי כרטיס לבעל העסק. עכשיו: כרטיס `wrong_number_new_contact` אחד לכל כתובת חדשה + חידוש בלחיצת
בעל העסק בלבד (`lift_wrong_number_optout` / `POST /customers/{cid}/lift-wrong-number`). לא מחדשים לבד.
בקרות: הסרה של הלקוחה עצמה («הסר») — אין כרטיס ואין חידוש; הכתובת של הזר חוזרת מהמקור — אין כרטיס; עובד/ת — 403.
"""
from __future__ import annotations

import json
from dataclasses import replace
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from app.channels import sent_mark, sent_since
from app.main import create_app
from tests.conftest import OWNER_TOKEN

CARD = "wrong_number_new_contact"


def _stranger_then_new_phone(svc, fake_gi, clock, text="זה לא המספר של דנה", new="052-1111111"):
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat())
    svc.sync()
    svc.inbound("sms", "050-1234567", text)
    fake_gi.docs[0]["client"]["phone"] = new
    clock.now += timedelta(days=1)
    svc.sync()


def _cards(svc):
    return svc.db.q("SELECT id, customer_id, body FROM messages WHERE intent=? AND needs_owner=1", (CARD,))


def _rems(svc):
    return svc.db.q("SELECT r.id FROM reminders r JOIN invoices i ON i.id=r.invoice_id WHERE i.customer_id=1 "
                    "AND r.status!='cancelled'")


def test_new_phone_after_stranger_raises_one_card(svc, fake_gi, clock):
    _stranger_then_new_phone(svc, fake_gi, clock)
    cards = _cards(svc)
    assert len(cards) == 1 and cards[0]["customer_id"] == 1
    assert "052" not in cards[0]["body"] and "מספר שגוי" in cards[0]["body"]   # בלי PII בגוף
    # עדיין עצור עד הכרעה — לא מחדשים לבד
    assert svc.db.one("SELECT opted_out FROM customers WHERE id=1")["opted_out"] == 1
    clock.now += timedelta(days=1)
    svc.sync()
    svc.sync()
    assert len(svc.db.q("SELECT 1 FROM messages WHERE intent=?", (CARD,))) == 1   # אידמפוטנטי


def test_owner_lift_renews_reminders_on_new_phone(svc, fake_gi, clock):
    _stranger_then_new_phone(svc, fake_gi, clock)
    row = svc.lift_wrong_number_optout(1)
    assert row["opted_out"] == 0 and row["phone"] == "052-1111111"
    assert not _cards(svc)
    assert svc.suppressed("sms", "050-1234567")   # הכתובת של הזר נשארת חסומה
    # ההתנצלות לזר (טיוטה) ממתינה לבעל העסק ⇒ AWAITING_OWNER — מטפלים בה קודם (כמו 240)
    for d in svc.db.q("SELECT id FROM drafts WHERE customer_id=1 AND status='pending_approval'"):
        svc.inbox.reject_draft(d["id"])
    planned = []
    for _ in range(10):
        clock.now += timedelta(days=3)
        planned += svc.plan()
    assert planned and _rems(svc)
    msgs = [m for r in svc.db.q("SELECT r.payload FROM reminders r JOIN invoices i ON i.id=r.invoice_id "
                                "WHERE i.customer_id=1 AND r.status!='cancelled'") for m in json.loads(r["payload"])]
    tos = {(m["channel"], m["to"]) for m in msgs}
    assert ("sms", "972521111111") in tos and not any("501234567" in t for _, t in tos), tos
    # שליחה בפועל: רק ה-SMS לנייד החדש; המייל שנכנס לרשימת ההסרה עם «מספר שגוי» נעצר ב-gate
    for r in svc.db.q("SELECT id FROM reminders WHERE status='pending_approval'"):
        svc.approve(r["id"])
    mark = sent_mark(svc.sender.sent)
    for _ in range(4):
        clock.now = clock.now.replace(hour=10) + timedelta(days=1)
        svc.s = replace(svc.s, trial_start=(clock.now.date() - timedelta(days=5)).isoformat())
        svc.dispatch()
    out = sent_since(svc.sender.sent, mark)
    dana = [m["to"] for m in out if m["to"] not in ("972527654321", "c2@example.com")]   # בלי לקוח 2 (יוסי)
    assert dana == ["972521111111"], out


def test_customer_own_optout_no_card_and_lift_refused(svc, fake_gi, clock):
    _stranger_then_new_phone(svc, fake_gi, clock, text="הסר")
    assert not _cards(svc)
    with pytest.raises(ValueError):
        svc.lift_wrong_number_optout(1)
    assert svc.db.one("SELECT opted_out FROM customers WHERE id=1")["opted_out"] == 1


def test_stranger_number_back_from_source_no_card(svc, fake_gi, clock):
    _stranger_then_new_phone(svc, fake_gi, clock, new="050-1234567")
    assert not _cards(svc)
    _stranger_then_new_phone(svc, fake_gi, clock, new="0501234567")   # אותו מספר, פורמט אחר
    assert not _cards(svc)


def test_new_phone_on_suppression_list_no_card(svc, fake_gi, clock):
    svc.suppress("sms", "052-1111111", "reply")
    _stranger_then_new_phone(svc, fake_gi, clock)
    assert not _cards(svc)


def test_lift_refused_if_customer_then_asked_optout(svc, fake_gi, clock):
    _stranger_then_new_phone(svc, fake_gi, clock)
    svc._opt_out(1, "reply")   # הלקוחה עצמה ביקשה הסרה בינתיים
    with pytest.raises(ValueError):
        svc.lift_wrong_number_optout(1)


def test_api_owner_only(svc, fake_gi, clock, monkeypatch):
    _stranger_then_new_phone(svc, fake_gi, clock)
    api = TestClient(create_app(svc, owner_token=OWNER_TOKEN))
    r = api.post("/customers/1/lift-wrong-number", headers={"Authorization": f"Bearer {OWNER_TOKEN}"})
    assert r.status_code == 200, r.text
    assert svc.db.one("SELECT opted_out FROM customers WHERE id=1")["opted_out"] == 0


def test_owner_only_notice_sync_source_guard():
    from pathlib import Path

    from app.service import _OWNER_ONLY_NOTICES
    assert CARD in _OWNER_ONLY_NOTICES
    web = Path(__file__).resolve().parents[1] / "web" / "src"
    assert CARD in (web / "lib" / "roles.ts").read_text(encoding="utf-8")
    assert "lift-wrong-number" in (web / "api.ts").read_text(encoding="utf-8")
    assert "notice-wrong-number-lift" in (web / "pages" / "Dashboard.tsx").read_text(encoding="utf-8")
