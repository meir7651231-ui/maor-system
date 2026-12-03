"""מנהל 602 — «הבא (3)» של 601: נתונים שמורים פגומים לא מפילים את התכנון היומי ואת ריצת השליחה.

הממצא: `plan()` (ה-cron היומי) ⇒ `_sweep_plans` פיענח `plans.installments` של כל הסדר פעיל בלי הגנה, ו-`dispatch`
פיענח את `reminders.payload` ובנה `Message(**m)` בלי הגנה ⇒ **הסדר אחד / תזכורת אחת פגומים** (DB שנערך ידנית /
שחזור חלקי / כתיבה שנקטעה) ⇒ חריגה ⇒ כל הריצה נופלת ⇒ אף תזכורת לא מתוכננת/יוצאת לאף לקוח.
המצופה: השורה הפגומה מדולגת (הסדר — לא נגעים בו; תזכורת — מבוטלת `payload_corrupt` + יומן), כל השאר כרגיל."""
from __future__ import annotations

from dataclasses import replace
from datetime import timedelta

from app.service import CollectService, _sha

JUNK = ("[[[", "[" * 5000 + "]" * 5000, '{"a":1}', '[{"x":1}]', '[{"amount_agorot":"x","due":"2026-12-01"}]',
        '[{"amount_agorot":100,"due":"לא-תאריך"}]', "[1,2]")


def _approved_plan(svc):
    svc.sync()
    cids = [r["customer_id"] for r in svc.db.q(
        "SELECT DISTINCT customer_id FROM invoices WHERE status='open' ORDER BY customer_id")]
    pids = [p for p in (svc.propose_plan(c, 3) for c in cids[:2]) if p]
    assert len(pids) == 2
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=30)).isoformat())
    svc.approve_plan(pids[0])
    return pids


def test_plan_items_helper():
    f = CollectService._plan_items
    ok = '[{"n":1,"due":"2026-12-01","amount_agorot":100}]'
    assert f({"installments": ok}) == [{"n": 1, "due": "2026-12-01", "amount_agorot": 100}]
    assert f({"installments": None}) == []
    assert f({"installments": "[]"}) == []
    for junk in JUNK:
        assert f({"installments": junk}) is None, junk[:20]


def test_daily_plan_survives_corrupt_installments(svc):
    pids = _approved_plan(svc)
    for junk in JUNK:
        svc.db.x("UPDATE plans SET installments=?, status='approved' WHERE id=?", (junk, pids[0]))
        svc.plan()                                    # קודם: ValueError/RecursionError/TypeError/KeyError
        st = svc.db.one("SELECT status FROM plans WHERE id=?", (pids[0],))["status"]
        assert st == "approved", (junk[:20], st)      # הפגום לא הושלם/הוחמץ בעיוור


def test_corrupt_invoice_ids_falls_back_to_anchor(svc):
    pids = _approved_plan(svc)
    p = svc.db.one("SELECT * FROM plans WHERE id=?", (pids[0],))
    for junk in ("[[[", "[" * 5000 + "]" * 5000, '{"a":1}', '["x"]', "[]", "[true]"):
        row = dict(p)
        row["invoice_ids"] = junk
        assert svc._plan_invoice_ids(row) == [p["invoice_id"]], junk[:20]
        svc.db.x("UPDATE plans SET invoice_ids=? WHERE id=?", (junk, pids[0]))
        svc.plan()
        assert svc._in_live_plan(p["invoice_id"])     # ההחזקה על חשבונית העוגן נשמרת
    good = dict(p)
    good["invoice_ids"] = "[5,6]"
    assert svc._plan_invoice_ids(good) == [5, 6]       # תקין ⇒ ביט-זהה


def test_dispatch_survives_corrupt_reminder_payload(svc):
    svc.sync()
    rids = svc.plan()
    assert len(rids) >= 2
    for rid in rids:
        svc.approve(rid, confirm_open=True)
    bad = rids[0]
    junk = '[{"channel":"sms"}]'                      # Message(**m) ⇒ TypeError
    # «אושר בדיוק הגוף הזה» — מדמים פגיעה שעוברת את בדיקת הגיבוב (שחזור חלקי של שתי העמודות)
    svc.db.x("UPDATE reminders SET payload=?, approved_hash=? WHERE id=?", (junk, _sha(junk), bad))
    sent = svc.dispatch()                             # קודם: TypeError ⇒ אף תזכורת לא יצאה
    st = svc.db.one("SELECT status, block_reason FROM reminders WHERE id=?", (bad,))
    assert (st["status"], st["block_reason"]) == ("cancelled", "payload_corrupt")
    assert svc.db.one("SELECT 1 FROM audit WHERE action='reminder_payload_corrupt'")
    others = [svc.db.one("SELECT status FROM reminders WHERE id=?", (i,)) for i in rids[1:]]
    assert any(r["status"].startswith("sent") for r in others), (sent, [r["status"] for r in others])


def test_reminder_messages_helper(svc):
    f = svc._reminder_messages
    assert f("[]") == []
    m = f('[{"channel":"sms","to":"972501234567","body":"שלום"}]')
    assert m and m[0].channel == "sms" and m[0].body == "שלום"
    for junk in ("{bad", "[" * 5000 + "]" * 5000, '{"a":1}', "[1]", '[{"channel":"sms"}]', '[{"zzz":1}]', None):
        assert f(junk) is None, str(junk)[:20]
