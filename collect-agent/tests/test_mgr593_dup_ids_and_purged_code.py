"""מנהל 593 · ביקורת 383 (תקיפה עצמית של 590–592).

1. `confirm_open_list` עם אותה חשבונית פעמיים (לחיצה כפולה / לקוח API): ב-paid הכתיבה השנייה נכשלה כי הפעולה
   עצמה סגרה את החשבונית ⇒ דווחה גם ב-`already_closed` («נסגרה בינתיים») — שקר כלפי בעל העסק; ב-still_open
   confirmed/due_fixed כפולים ב-audit.
2. `_short_code` על שורה שנקראה לפני `purge_closed` (ר-10): ה-UPDATE המותנה `short_code IS NULL` עבר ⇒ קוד חדש
   נכתב על חשבונית מותממת. עכשיו מותנה גם `purged_at IS NULL` ולא נשמר דבר.
"""
from __future__ import annotations

import json

import pytest


def _iid(s, num="1001"):
    return s.db.one("SELECT id FROM invoices WHERE number=?", (num,))["id"]


def _last_audit(svc, action):
    r = svc.db.one("SELECT detail FROM audit WHERE action=? ORDER BY id DESC LIMIT 1", (action,))
    return json.loads(r["detail"])


def test_paid_twice_not_reported_already_closed(svc):
    svc.sync()
    iid = _iid(svc)
    out = svc.confirm_open_list([], [iid, iid])
    assert out["paid"] == [iid]
    assert out["already_closed"] == []
    assert svc._invoice(iid)["status"] == "closed"


def test_still_open_twice_single_entries(svc):
    svc.sync()
    iid = _iid(svc)
    out = svc.confirm_open_list([iid, iid], [], due={iid: "2026-12-31"})
    assert out["due_fixed"] == [iid]
    assert out["already_closed"] == []
    d = _last_audit(svc, "open_list_confirmed")   # בתשובה «confirmed» = רשימת open_list()
    assert d["confirmed"] == [iid] and d["due_fixed"] == [iid]


def test_order_preserved_after_dedupe(svc):
    svc.sync()
    ids = [r["id"] for r in svc.db.q("SELECT id FROM invoices WHERE status='open' ORDER BY id DESC")]
    if len(ids) < 2:
        pytest.skip("דרושות שתי חשבוניות פתוחות")
    a, b = ids[0], ids[1]
    svc.confirm_open_list([a, b, a], [])
    assert _last_audit(svc, "open_list_confirmed")["confirmed"] == [a, b]


def test_both_sides_still_rejected(svc):
    svc.sync()
    iid = _iid(svc)
    with pytest.raises(ValueError):
        svc.confirm_open_list([iid, iid], [iid])


def test_stale_row_after_purge_no_code_written(svc):
    svc.sync()
    iid = _iid(svc)
    row = svc.db.one("SELECT * FROM invoices WHERE id=?", (iid,))
    assert row["short_code"] is None
    svc.db.x("UPDATE invoices SET status='closed', closed_at='2020-01-01T00:00:00', "
             "purged_at='2020-01-02T00:00:00', payment_url=NULL, short_code=NULL WHERE id=?", (iid,))
    code = svc._short_code(row)               # שורה ישנה (נקראה לפני ההתממה)
    assert code and len(code) == 7
    assert svc.db.one("SELECT short_code FROM invoices WHERE id=?", (iid,))["short_code"] is None
    with pytest.raises(KeyError):
        svc.landing(code)


def test_live_row_still_gets_stable_code(svc):
    svc.sync()
    row = svc.db.one("SELECT * FROM invoices WHERE number='1001'")
    c1 = svc._short_code(row)
    c2 = svc._short_code(row)
    assert c1 == c2 == svc.db.one("SELECT short_code FROM invoices WHERE id=?", (row["id"],))["short_code"]
