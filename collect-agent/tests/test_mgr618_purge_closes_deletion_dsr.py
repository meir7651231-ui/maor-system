"""מנהל 618 (מבקר 401 · PPPPP🟡): ההתממה סוגרת בקשת **מחיקה** פתוחה שהיא ענתה עליה — done + תיעוד + יומן
`dsr_closed` (system, by_purge) פעם אחת; בלי התראות «נותרו ימים»/«עברה את המועד» אחריה; ריפוי מותמם ישן;
עיון/תיקון ובקשות של לקוח לא-מותמם — לא נגועות."""
import json
from datetime import timedelta

import pytest

from app import dsr


@pytest.fixture
def closed_cust(svc, clock):
    svc.sync()
    c = svc.db.one("SELECT * FROM customers WHERE phone LIKE '05%' AND opted_out=0 ORDER BY id")
    for i in svc.db.q("SELECT id FROM invoices WHERE customer_id=? AND status='open'", (c["id"],)):
        svc.mark_paid_outside(i["id"])
    clock.now += timedelta(days=95)
    return c


def _row(svc, rid):
    return svc.db.one("SELECT * FROM dsr WHERE id=?", (rid,))


def test_deletion_closed_with_note_and_audit_once(svc, closed_cust):
    rid = dsr.open_request(svc, closed_cust["id"], "deletion", "sms", note="נא למחוק את פרטיי")
    svc.purge_closed()
    svc.purge_closed()
    r = _row(svc, rid)
    assert r["status"] == "done" and r["done_at"]
    assert "התממה" in r["note"] and "נא למחוק" not in r["note"]
    rows = svc.db.q("SELECT actor, detail FROM audit WHERE action='dsr_closed'")
    assert len(rows) == 1 and rows[0]["actor"] == "system"
    d = json.loads(rows[0]["detail"])
    assert d == {"dsr": rid, "late": False, "by_purge": True}


def test_no_soon_or_late_alarm_after_purge(svc, closed_cust, clock):
    dsr.open_request(svc, closed_cust["id"], "deletion", "sms")
    svc.purge_closed()
    for days in (27, 10):
        clock.now += timedelta(days=days)
        assert dsr.sweep(svc) == 0
    assert not svc.db.q("SELECT 1 FROM messages WHERE intent='dsr' AND message_id NOT LIKE '%:open'")


def test_listing_shows_closed_not_overdue(svc, closed_cust, clock):
    dsr.open_request(svc, closed_cust["id"], "deletion", "sms")
    svc.purge_closed()
    clock.now += timedelta(days=40)
    row = dsr.listing(svc)[0]
    assert row["status"] == "done" and not row["overdue"]


def test_heals_previously_purged_customer(svc, closed_cust):
    rid = dsr.open_request(svc, closed_cust["id"], "deletion", "sms")
    svc.purge_closed()
    svc.db.x("UPDATE dsr SET status='open', done_at=NULL WHERE id=?", (rid,))   # DB מלפני 618
    svc.purge_closed()
    assert _row(svc, rid)["status"] == "done"


def test_late_flag_when_already_overdue(svc, closed_cust):
    rid = dsr.open_request(svc, closed_cust["id"], "deletion", "sms")
    svc.purge_closed()
    svc.db.x("UPDATE dsr SET status='open', due_at='2000-01-01T00:00:00+00:00' WHERE id=?", (rid,))
    svc.purge_closed()
    d = json.loads(svc.db.q("SELECT detail FROM audit WHERE action='dsr_closed'")[-1]["detail"])
    assert d["late"] is True


def test_access_request_untouched(svc, closed_cust):
    rid = dsr.open_request(svc, closed_cust["id"], "access", "sms")
    svc.purge_closed()
    assert _row(svc, rid)["status"] == "open"   # 615: דוחה התממה, נשארת לבעל העסק


def test_unpurged_customer_deletion_untouched(svc, closed_cust):
    other = svc.db.one("SELECT id FROM customers WHERE id<>? AND purged_at IS NULL ORDER BY id",
                       (closed_cust["id"],))
    rid = dsr.open_request(svc, other["id"], "deletion", "sms")
    svc.purge_closed()
    if svc.db.one("SELECT purged_at FROM customers WHERE id=?", (other["id"],))["purged_at"] is None:
        assert _row(svc, rid)["status"] == "open"


def test_source_guard_called_before_cards():
    import inspect

    from app.service import CollectService as Service
    src = inspect.getsource(Service._purge_rows)
    assert src.index("_close_purged_dsr_deletions(") < src.index("_close_purged_cards(")


def test_alert_with_content_after_purge_stays_open(svc, closed_cust, clock):
    """`_close_purged_cards` סוגר רק כרטיסים שרוקנו — התראת איחור על עיון שעבר את התקרה נשארת גלויה."""
    rid = dsr.open_request(svc, closed_cust["id"], "access", "sms")
    clock.now += timedelta(days=181)
    svc.purge_closed()   # מעבר לתקרה ⇒ מותמם, בקשת העיון עדיין פתוחה
    assert _row(svc, rid)["status"] == "open"
    dsr.sweep(svc)
    svc.purge_closed()
    late = svc.db.q("SELECT 1 FROM messages WHERE intent='dsr' AND needs_owner=1 AND body LIKE '%עברה את המועד%'")
    assert late
