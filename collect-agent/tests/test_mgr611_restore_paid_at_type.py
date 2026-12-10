"""מנהל 611 — KKKKK (מבקר 396): `at` מסוג שגוי ביומן השלילות (`inv_paid`) נכתב ל-DB בלי בדיקה.
אובייקט/רשימה ⇒ כל השחזור נכשל; מספר/טקסט-לא-תאריך ⇒ closed_at פגום ⇒ הדשבורד נופל.
תיקון: `_iso_at` — רק מחרוזת ISO תקינה, אחרת עכשיו (גם בנתיב הממתין); `_collection_series` מדלג על closed_at פגום."""
from datetime import datetime

import pytest

from app import restore_guard as rg


def _apply(svc, at, num="1002"):
    svc.sync()
    i = svc.db.one("SELECT id, external_id FROM invoices WHERE number=?", (num,))
    res = rg.paid_marks_apply(svc.db.conn, [{"kind": "inv_paid", "key": rg.invoice_key(i["external_id"], i["id"]),
                                             "paid": True, "at": at}])
    return res, svc.db.one("SELECT status, closed_at, owner_paid_at FROM invoices WHERE id=?", (i["id"],))


@pytest.mark.parametrize("at", [{"x": 1}, [1, 2], 5, 1.5, True, "garbage", "", "2026-13-45"])
def test_bad_at_becomes_now(svc, at):
    res, row = _apply(svc, at)
    assert res["paid_marks"] == 1 and row["status"] == "closed"
    for col in ("closed_at", "owner_paid_at"):
        assert isinstance(row[col], str)
        datetime.fromisoformat(row[col])
    svc.dashboard()


def test_valid_at_kept_bit_identical(svc):
    """מנהל 741 (WWWWWWWWW): «ביט-זהה» חל על ערך עם היסט (כך השירות כותב); נאיבי מקבל היסט של שעון ישראל."""
    _, row = _apply(svc, "2026-11-01T10:00:00+02:00")
    assert row["closed_at"] == row["owner_paid_at"] == "2026-11-01T10:00:00+02:00"


def test_naive_at_gets_israel_offset(svc):
    _, row = _apply(svc, "2026-11-01T10:00:00")
    assert row["closed_at"] == row["owner_paid_at"] == "2026-11-01T10:00:00+02:00"


@pytest.mark.parametrize("at", [{"x": 1}, 7, "nope"])
def test_pending_path_sanitized(svc, at):
    svc.sync()
    res = rg.paid_marks_apply(svc.db.conn, [{"kind": "inv_paid", "key": rg.invoice_key("EXT-NEW-611", None),
                                             "paid": True, "at": at}])
    assert res["paid_pending"] == 1
    got = svc.db.conn.execute("SELECT at FROM restore_paid_pending").fetchone()[0]
    datetime.fromisoformat(got)


def test_iso_at_helper():
    assert rg._iso_at("2026-11-01") == "2026-11-01T00:00:00+02:00"   # מנהל 741: תמיד עם היסט
    for bad in (None, {}, [], 3, False, "x"):
        datetime.fromisoformat(rg._iso_at(bad))


@pytest.mark.parametrize("bad", ["5", "garbage", "2026-99-99"])
def test_dashboard_survives_corrupt_closed_at(svc, bad):
    """הגנה כפולה: closed_at פגום שכבר ב-DB (שחזור לפני התיקון) לא מפיל את מסך הבית."""
    svc.sync()
    svc.db.conn.execute("UPDATE invoices SET status='closed', closed_at=? WHERE number='1002'", (bad,))
    svc.dashboard()
