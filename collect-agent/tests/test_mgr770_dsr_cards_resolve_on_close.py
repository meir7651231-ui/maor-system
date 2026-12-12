"""מנהל 770 (מבקר 511 · OOOOOOOOOO 🟡): סגירת בקשת עיון/תיקון/מחיקה מורידה את כרטיסי ההתראה שלה
(`dsr:{id}:open/soon/late`) מ«דורש טיפול שלך» — ידנית, בהתממה, וריפוי למה שנסגר לפני התיקון. כרטיסים של
בקשה אחרת (גם מזהה עם אותה תחילית: 1 מול 11) ושל בקשה פתוחה — לא נגועים; הכרטיס נשאר בהיסטוריה."""
from __future__ import annotations

import json
from datetime import timedelta

from app import dsr


def _cards(svc, rid):
    return {r["message_id"].rsplit(":", 1)[1]: r["needs_owner"] for r in svc.db.q(
        "SELECT message_id, needs_owner FROM messages WHERE intent='dsr' AND message_id LIKE ?",
        (f"dsr:{rid}:%",))}


def _audits(svc):
    return [json.loads(r["detail"]) for r in svc.db.q(
        "SELECT detail FROM audit WHERE action='dsr_cards_resolved' ORDER BY id")]


def test_close_resolves_open_soon_and_late(svc, fake_gi, clock):
    svc.sync()
    rid = dsr.open_request(svc, 1, "access", "sms")
    clock.now += timedelta(days=27)
    dsr.sweep(svc)
    clock.now += timedelta(days=10)
    dsr.sweep(svc)
    assert _cards(svc, rid) == {"open": 1, "soon": 1, "late": 1}
    dsr.close_request(svc, rid, "נשלח ייצוא מלא ללקוח במייל")
    assert _cards(svc, rid) == {"open": 0, "soon": 0, "late": 0}   # יורד, לא נמחק
    assert _audits(svc) == [{"dsr": rid, "n": 3, "why": "closed"}]


def test_other_requests_untouched_including_prefix_ids(svc, fake_gi, clock):
    svc.sync()
    first = dsr.open_request(svc, 1, "access", "sms")
    others = [dsr.open_request(svc, None, "correction", "owner") for _ in range(11)]
    assert first == 1 and others[-1] == 12 and 11 in others
    dsr.close_request(svc, first, "נמסר עיון ללקוח")
    assert _cards(svc, first) == {"open": 0}
    for rid in others:
        assert _cards(svc, rid) == {"open": 1}, rid
    # הכיוון ההפוך: סגירת 11 לא נוגעת ב-1… (כבר סגור) ולא ב-12
    dsr.close_request(svc, 11, "תוקן ונמסר אישור")
    assert _cards(svc, 11) == {"open": 0} and _cards(svc, 12) == {"open": 1}


def test_non_dsr_card_with_same_key_untouched(svc, fake_gi):
    svc.sync()
    rid = dsr.open_request(svc, 1, "access", "sms")
    svc.db.x("INSERT INTO messages(customer_id,direction,channel,body,intent,needs_owner,message_id,created_at) "
             "VALUES(1,'system','owner','x','other',1,?,?)", (f"dsr:{rid}:open", svc.clock().isoformat()))
    dsr.close_request(svc, rid, "נמסר עיון ללקוח")
    assert svc.db.one("SELECT needs_owner FROM messages WHERE intent='other'")["needs_owner"] == 1


def test_sweep_after_close_opens_nothing_and_no_second_audit(svc, fake_gi, clock):
    svc.sync()
    rid = dsr.open_request(svc, 1, "deletion", "sms")
    dsr.close_request(svc, rid, "נמחק ידנית מהמערכת")
    for days in (27, 10):
        clock.now += timedelta(days=days)
        assert dsr.sweep(svc) == 0
    assert _cards(svc, rid) == {"open": 0}
    assert len(_audits(svc)) == 1


def test_card_already_handled_by_owner_no_audit(svc, fake_gi):
    svc.sync()
    rid = dsr.open_request(svc, 1, "access", "sms")
    svc.db.x("UPDATE messages SET needs_owner=0 WHERE intent='dsr'")   # בעל העסק סימן «טופל»
    dsr.close_request(svc, rid, "נמסר עיון ללקוח")
    assert _audits(svc) == []


def test_sweep_heals_request_closed_before_fix(svc, fake_gi, clock):
    svc.sync()
    rid = dsr.open_request(svc, 1, "access", "sms")
    live = dsr.open_request(svc, 2, "access", "sms")
    svc.db.x("UPDATE dsr SET status='done', done_at=? WHERE id=?", (svc.clock().isoformat(), rid))   # DB ישן
    assert dsr.sweep(svc) == 0   # ריפוי לא נספר כהתראה חדשה
    assert _cards(svc, rid) == {"open": 0} and _cards(svc, live) == {"open": 1}
    assert _audits(svc) == [{"dsr": rid, "n": 1, "why": "not_open"}]


def test_sweep_heals_card_of_missing_request_and_ignores_broken_key(svc, fake_gi):
    svc.sync()
    rid = dsr.open_request(svc, 1, "access", "sms")
    svc.db.x("DELETE FROM dsr WHERE id=?", (rid,))
    svc.db.x("INSERT INTO messages(customer_id,direction,channel,body,intent,needs_owner,message_id,created_at) "
             "VALUES(1,'system','owner','x','dsr',1,'dsr:abc:open',?)", (svc.clock().isoformat(),))
    dsr.sweep(svc)
    assert _cards(svc, rid) == {"open": 0}
    assert svc.db.one("SELECT needs_owner FROM messages WHERE message_id='dsr:abc:open'")["needs_owner"] == 1


def test_purge_closing_deletion_resolves_cards(svc, fake_gi, clock):
    svc.sync()
    c = svc.db.one("SELECT * FROM customers WHERE phone LIKE '05%' AND opted_out=0 ORDER BY id")
    for i in svc.db.q("SELECT id FROM invoices WHERE customer_id=? AND status='open'", (c["id"],)):
        svc.mark_paid_outside(i["id"])
    clock.now += timedelta(days=95)
    rid = dsr.open_request(svc, c["id"], "deletion", "sms")
    svc.purge_closed()
    assert svc.db.one("SELECT status FROM dsr WHERE id=?", (rid,))["status"] == "done"
    assert _cards(svc, rid) == {"open": 0}
    assert {"dsr": rid, "n": 1, "why": "by_purge"} in _audits(svc)


def test_failed_close_keeps_cards(svc, fake_gi):
    svc.sync()
    rid = dsr.open_request(svc, 1, "access", "sms")
    try:
        dsr.close_request(svc, rid, "קצר")
    except ValueError:
        pass
    assert _cards(svc, rid) == {"open": 1} and _audits(svc) == []
