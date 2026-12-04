"""מנהל 616 (מבקר 400 · OOOOO🟡): כרטיסי «דורש טיפול שלך» (`messages.needs_owner=1`) של לקוח מותמם נסגרים
בהתממה — לא כרטיסים ריקים ב-/owner/inbox. יומן `owner_cards_purged` פעם אחת; ריפוי של מותמם ישן; לקוח לא-מותמם
ביט-זהה; כרטיס פתוח עדיין דוחה את ההתממה (158א) עד התקרה."""
import json
from dataclasses import replace
from datetime import timedelta

import pytest


def _cards(svc, cid):
    return svc.db.q("SELECT id FROM messages WHERE customer_id=? AND needs_owner=1", (cid,))


@pytest.fixture
def with_cards(svc, clock):
    svc.sync()
    c = svc.db.one("SELECT * FROM customers WHERE phone LIKE '05%' AND opted_out=0 ORDER BY id")
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat())
    for txt in ("יש לי שאלה לגבי החשבונית, תתקשרו אליי בבקשה", "אני רוצה לדבר עם עורך דין"):
        svc.inbound("sms", c["phone"], txt)
    assert len(_cards(svc, c["id"])) >= 2
    for i in svc.db.q("SELECT id FROM invoices WHERE customer_id=? AND status='open'", (c["id"],)):
        svc.mark_paid_outside(i["id"])
    return c


def test_open_card_still_defers_purge(svc, clock, with_cards):
    clock.now += timedelta(days=100)
    svc.purge_closed()
    row = svc.db.one("SELECT phone, purged_at FROM customers WHERE id=?", (with_cards["id"],))
    assert row["purged_at"] is None and row["phone"] == with_cards["phone"]
    assert _cards(svc, with_cards["id"])   # הכרטיס עוד פתוח ומלא


def test_after_cap_purged_cards_closed_and_audited_once(svc, clock, with_cards):
    clock.now += timedelta(days=100)
    svc.purge_closed()
    clock.now += timedelta(days=100)
    svc.purge_closed()
    cid = with_cards["id"]
    assert svc.db.one("SELECT purged_at FROM customers WHERE id=?", (cid,))["purged_at"]
    assert not _cards(svc, cid)
    svc.purge_closed()
    logs = [json.loads(r["detail"]) for r in svc.db.q("SELECT detail FROM audit WHERE action='owner_cards_purged'")]
    assert [d for d in logs if d["customer_id"] == cid] and len([d for d in logs if d["customer_id"] == cid]) == 1
    # ה-SQL של /owner/inbox (main.py) — אין כרטיס של המותמם
    assert not svc.db.q("SELECT id FROM messages WHERE needs_owner=1 AND customer_id=?", (cid,))


def test_heals_legacy_purged_customer(svc, clock, with_cards):
    cid = with_cards["id"]
    # מותמם לפני 616: כרטיס פתוח עם גוף ריק
    svc.db.x("UPDATE messages SET body='', payload=NULL WHERE customer_id=?", (cid,))
    svc.db.x("UPDATE customers SET name=NULL, phone=NULL, email=NULL, purged_at=? WHERE id=?",
             ("2026-01-01T00:00:00", cid))
    assert _cards(svc, cid)
    svc.purge_closed()
    assert not _cards(svc, cid)


def test_non_purged_customer_cards_untouched(svc, clock):
    svc.sync()
    c = svc.db.one("SELECT * FROM customers WHERE phone LIKE '05%' AND opted_out=0 ORDER BY id")
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat())
    svc.inbound("sms", c["phone"], "תתקשרו אליי בבקשה")
    before = [r["id"] for r in _cards(svc, c["id"])]
    assert before
    svc.purge_closed()
    assert [r["id"] for r in _cards(svc, c["id"])] == before
    assert not svc.db.one("SELECT 1 FROM audit WHERE action='owner_cards_purged'")
