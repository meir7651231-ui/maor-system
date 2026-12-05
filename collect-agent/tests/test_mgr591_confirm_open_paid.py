"""מנהל 591 · סריקת check-then-write ב-`service.py` (המשך 587–590): «שולם» דרך אישור רשימת הפתוחות.

`confirm_open_list(paid=[...])` בדק «פתוחה?» ואז כתב `status='closed', owner_paid_at=...` בלי תנאי, ובנוסף —
בניגוד ל«שולם» מהדשבורד (`mark_paid_outside`) — לא נרשם ביומן השלילות ולא הוריד כרטיס «שילמתי»:
1. מרוץ: «שולם» מהדשבורד (מכשיר אחר) באמצע ⇒ שני audit «שולם», closed_at נדרס.
2. מרוץ: המקור סגר באמצע (סנכרון) ⇒ owner_paid_at נכתב על חשבונית שנסגרה במקור ⇒ «בטל שולם» פותח אותה.
3. שחזור מגיבוי שקדם לאישור ⇒ «שולם» נעלם ⇒ תזכורת על חוב ששולם (NNNN, מבקר 372, רק במסלול הזה).
4. כרטיס «שילמתי» נשאר ב«דורש טיפול» אחרי שבעל העסק סימן «שולם» (מבקר 284, רק במסלול הזה).
"""
from __future__ import annotations

from dataclasses import replace
from datetime import timedelta

from app.backup import create_backup, restore_backup
from app.db import DB
from app.secretbox import SecretBox, generate_key
from app.service import CollectService


def _iid(s, num="1001"):
    return s.db.one("SELECT id FROM invoices WHERE number=?", (num,))["id"]


def _before_write(svc, monkeypatch, match, inner):
    """מריץ את `inner` פעם אחת — רגע לפני הכתיבה הראשונה ש-`match(sql)` (אחרי שהבדיקה של «פתוחה?» כבר עברה).
    עוטף גם `x` וגם `update` (אחרת בדיקה עוברת על קוד מתוקן בלי שהמרוץ קרה)."""
    state = {"done": False}
    for name in ("x", "update"):
        real = getattr(svc.db, name)

        def hooked(sql, args=(), _real=real):
            if not state["done"] and match(sql):
                state["done"] = True
                inner()
            return _real(sql, args)
        monkeypatch.setattr(svc.db, name, hooked)
    return state


def _before_close_write(svc, monkeypatch, inner):
    return _before_write(svc, monkeypatch,
                         lambda sql: "SET status='closed', open_reviewed_at" in sql and "owner_paid_at=?" in sql, inner)


def _count(svc, action):
    return svc.db.one("SELECT COUNT(*) c FROM audit WHERE action=?", (action,))["c"]


def test_concurrent_dashboard_mark_not_doubled(svc, monkeypatch):
    svc.sync()
    iid = _iid(svc)
    st = _before_close_write(svc, monkeypatch, lambda: svc.mark_paid_outside(iid))
    out = svc.confirm_open_list([], [iid])
    assert st["done"]
    marked = svc.db.one("SELECT closed_at, owner_paid_at FROM invoices WHERE id=?", (iid,))
    assert iid not in out["paid"] and iid in out["already_closed"]
    assert _count(svc, "invoice_marked_paid") == 1
    assert marked["closed_at"] == marked["owner_paid_at"]


def test_source_closed_midway_not_marked_by_owner(svc, monkeypatch, clock):
    svc.sync()
    iid = _iid(svc)
    t = (clock() - timedelta(minutes=1)).isoformat()
    st = _before_close_write(svc, monkeypatch, lambda: svc.db.x(
        "UPDATE invoices SET status='closed', closed_at=?, close_reason='source' WHERE id=?", (t, iid)))
    out = svc.confirm_open_list([], [iid])
    assert st["done"]
    inv = svc.db.one("SELECT owner_paid_at, closed_at, close_reason FROM invoices WHERE id=?", (iid,))
    assert inv["owner_paid_at"] is None, "נסגרה במקור — לא «שולם» ידני (אחרת «בטל שולם» פותח אותה)"
    assert (inv["closed_at"], inv["close_reason"]) == (t, "source")
    assert out["already_closed"] == [iid] and out["paid"] == []


def test_still_open_midway_closed_no_review_stamp_on_closed(svc, monkeypatch):
    """«עדיין פתוח» + תיקון מועד על חשבונית שנסגרה באמצע ⇒ לא נוגעים בה (לא «אושרה» בדיעבד)."""
    svc.sync()
    iid = _iid(svc)
    due0 = svc.db.one("SELECT due FROM invoices WHERE id=?", (iid,))["due"]
    st = _before_write(svc, monkeypatch, lambda sql: sql.startswith("UPDATE invoices SET due=?"),
                       lambda: svc.db.conn.execute("UPDATE invoices SET status='closed', closed_at=? WHERE id=?",
                                                   ("2026-11-08T09:00:00+02:00", iid)))
    out = svc.confirm_open_list([iid], [], due={iid: "2026-12-01"})
    assert st["done"]
    inv = svc.db.one("SELECT due, open_reviewed_at FROM invoices WHERE id=?", (iid,))
    assert inv["open_reviewed_at"] is None and inv["due"] == due0
    assert out["confirmed"] == [] and out["due_fixed"] == [] and out["already_closed"] == [iid]


def test_sequential_unchanged(svc):
    svc.sync()
    iid = _iid(svc)
    out = svc.confirm_open_list([], [iid])
    assert out["paid"] == [iid] and out["already_closed"] == []
    inv = svc.db.one("SELECT status, owner_paid_at, closed_at FROM invoices WHERE id=?", (iid,))
    assert inv["status"] == "closed" and inv["owner_paid_at"] and inv["closed_at"]
    assert svc.reopen_invoice(iid)["status"] == "open"   # ניתן לביטול כמו «שולם» מהדשבורד


def test_confirm_paid_survives_restore(svc, clock, tmp_path):
    box = SecretBox.from_spec(f"k1:{generate_key()}")
    led = tmp_path / "optout.ledger"
    svc.s = replace(svc.s, optout_ledger=str(led))
    svc.sync()
    bk = create_backup(svc.db.conn, tmp_path / "b.gbk", box)
    svc.confirm_open_list([], [_iid(svc)])
    s2 = CollectService(svc.s, DB(str(restore_backup(bk, tmp_path / "r.db", box, ledger=str(led)))),
                        gi=svc.gi, clock=clock)
    inv = s2.db.one("SELECT status, owner_paid_at FROM invoices WHERE number='1001'")
    assert inv["status"] == "closed" and inv["owner_paid_at"], "«שולם» מאישור הרשימה נעלם בשחזור"


def test_confirm_paid_resolves_paid_claim_card(svc, clock):
    svc.sync()
    r = svc.inbound("sms", "050-1234567", "שילמתי אתמול בהעברה")
    if r.get("draft_id"):
        svc.inbox.approve_draft(r["draft_id"])
    clock.now += timedelta(minutes=5)
    svc.confirm_open_list([], [_iid(svc)])
    assert svc.db.one("SELECT needs_owner FROM messages WHERE intent='paid_claim'")["needs_owner"] == 0
    assert _count(svc, "paid_claim_confirmed_by_owner") == 1
