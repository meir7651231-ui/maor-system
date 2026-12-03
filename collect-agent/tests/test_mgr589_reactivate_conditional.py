"""מנהל 589 · סגירת XXXX (מבקר 379 🟡): `reactivate_id` כותב ב-UPDATE מותנה `active=0`.

בקשת «הפעלה מחדש» ישנה (קראה «מושבת/ת» לפני שבלשונית אחרת הופעל/ה וקודם/ה לבעלים) לא מורידה את
התפקיד, לא כותבת audit «team_reactivated» ולא מבטלת סשנים שוב. הפעלה רגילה של מושבת/ת — ללא שינוי.
"""
from app.users import Users

PW = "correct-horse-battery-9"


def _setup(svc):
    u = Users(svc.db, svc.clock)
    u.create("a@s.example", "א", PW)
    u.create("d@s.example", "ד", PW, role="staff")
    did = svc.db.one("SELECT id FROM users WHERE email='d@s.example'")["id"]
    return u, did


def _audits(svc, action):
    return svc.db.one("SELECT COUNT(*) c FROM audit WHERE action=?", (action,))["c"]


def test_normal_reactivate_unchanged(svc):
    u, did = _setup(svc)
    u.deactivate("d@s.example")
    before = _audits(svc, "team_reactivated")
    assert u.reactivate_id(did) == {"name": "ד", "was_active": False}
    row = svc.db.one("SELECT active, role FROM users WHERE id=?", (did,))
    assert (row["active"], row["role"]) == (1, "staff")
    assert _audits(svc, "team_reactivated") == before + 1


def test_stale_reactivate_keeps_owner_role_and_no_audit(svc, monkeypatch):
    u, did = _setup(svc)
    u.deactivate("d@s.example")
    real_by_id = u._by_id
    # הבקשה הישנה קראה «מושבת/ת»; עד הכתיבה — הופעל/ה וקודם/ה לבעלים במקום אחר
    stale = dict(real_by_id(did))
    u.reactivate_id(did)
    u.set_role_id(did, "owner")
    before = _audits(svc, "team_reactivated")
    monkeypatch.setattr(u, "_by_id", lambda uid: stale)
    assert u.reactivate_id(did) == {"name": "ד", "was_active": True}
    row = svc.db.one("SELECT active, role FROM users WHERE id=?", (did,))
    assert (row["active"], row["role"]) == (1, "owner")
    assert _audits(svc, "team_reactivated") == before


def test_already_active_is_noop(svc):
    u, did = _setup(svc)
    assert u.reactivate_id(did) == {"name": "ד", "was_active": True}
    assert svc.db.one("SELECT role FROM users WHERE id=?", (did,))["role"] == "staff"
