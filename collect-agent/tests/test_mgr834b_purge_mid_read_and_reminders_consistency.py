"""BACKLOG מנהל 834 → גבי שרת (הרחבת הרתמה): שני הפערים שהרתמה של 834 רשמה במפורש כ«לא מוכח».

(1) כותב שמוחק / מאנונם באמצע קריאה — `purge_closed` (ר-10 / מחיקה לפי §14 עוברת באותה התממה) נוחת בין שאילתות
    של `/export`, `/customers/{cid}/data` (של **אותו** לקוח שמותמם), `/customers`, `/reminders`, `/audit`. אף קורא
    לא מחזיר 500.
(2) עקביות תוכן ב-`/reminders?view=list` (לא רק «בלי 500»): בכל שורה invoice_count = מספר המזהים = מספר המספרים,
    ומספר העוגן ברשימה — גם כשכתיבה (ייבוא / שליחה / מחיקה) נוחתת באמצע. תמונה «תפורה» משני רגעים תיפול כאן.
"""
from __future__ import annotations

from datetime import timedelta

import pytest

from app.service import _iso
from tests.test_mgr834_readers_survive_mid_read_writes import READERS, _fire_points, _Rig


class _PurgeRig(_Rig):
    def w_purge(self):
        """הלקוח החי הבא (הראשון — אותו לקוח ש-/customers/{cid}/data קורא) ⇒ כל החשבוניות שלו נסגרו לפני 100 יום ⇒
        purge_closed ⇒ ההודעות מרוקנות והלקוח מותמם — באמצע הקריאה."""
        c = self.svc.db.one("SELECT id FROM customers WHERE purged_at IS NULL AND legal_hold IS NULL ORDER BY id")
        if not c:
            return
        old = _iso(self.svc.clock() - timedelta(days=100))
        self.svc.db.x("UPDATE invoices SET status='closed', closed_at=? WHERE customer_id=?", (old, c["id"]))
        self.svc.purge_closed(actor="owner:race")


@pytest.fixture
def prig(monkeypatch):
    return _PurgeRig(monkeypatch)


PURGE_READERS = ["/export", "/customers/{cid}/data", "/customers", "/reminders?view=list", "/reminders?view=summary",
                 "/audit", "/dsr", "/conversation/drafts?status=all", "morning._summary"]


@pytest.mark.open_review
@pytest.mark.parametrize("name", PURGE_READERS)
def test_reader_never_500_when_purge_lands_mid_read(prig, name):
    reader = READERS[name]
    prig.read(reader)
    base = prig.count
    assert base >= 1
    prig.writer = prig.w_purge
    for k in _fire_points(base):
        prig.read(reader, fire_at=k)
    assert prig.landed, "אף מחיקה לא נחתה באמצע הקריאה"
    assert not prig.writer_errors, prig.writer_errors[:3]
    assert prig.svc.db.one("SELECT COUNT(*) n FROM customers WHERE purged_at IS NOT NULL")["n"] >= 1, "לא הותמם אף לקוח"


def _consistent(rig):
    r = rig.api.get("/reminders?view=list")
    assert r.status_code == 200, r.text[:300]
    for row in r.json():
        assert row["invoice_count"] == len(row["invoice_ids"]) == len(row["numbers"]), row
        assert row["number"] is None or row["number"] in row["numbers"] or not row["numbers"], row


@pytest.mark.open_review
@pytest.mark.parametrize("writer", ["w_csv", "w_inbound", "w_approve_send", "w_raw", "w_purge"])
def test_reminders_list_rows_consistent_mid_write(prig, writer):
    prig.read(_consistent)
    base = prig.count
    prig.writer = getattr(prig, writer)
    for k in _fire_points(base):
        prig.read(_consistent, fire_at=k)
    assert prig.landed


def test_control_purge_changes_data_between_queries(prig):
    """בקרה: הרתמה לא עיוורת — קורא נאיבי שקורא את שם הלקוח הראשון פעמיים רואה ערכים שונים כשהמחיקה נוחתת ביניהן
    (אותו לקוח ש-/customers/{cid}/data קורא מותמם באמצע הקריאה)."""
    seen = []

    def naive(rig):
        cid = rig.svc.db.q("SELECT MIN(id) i FROM customers")[0]["i"]
        seen.append([rig.svc.db.q("SELECT name FROM customers WHERE id=?", (cid,))[0]["name"] for _ in range(2)])

    prig.writer = prig.w_purge
    prig.read(naive, fire_at=2)
    assert prig.landed and seen[-1][0] and seen[-1][1] is None, seen
