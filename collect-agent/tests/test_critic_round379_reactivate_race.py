"""גבי מבקר סבב 379 · XXXX 🟡 — שארית ממשפחת WWWW: «הפעלה מחדש» לא מותנית.

WWWW ✓ (587): `set_role` ו-`deactivate` כותבים ב-UPDATE מותנה אטומי ⇒ אין 0 בעלים במרוץ הורדה/השבתה.
אבל `app/users.py` → `reactivate_id` קורא «מושבת?» ואז `UPDATE users SET active=1, role='staff' WHERE id=?`
**בלי תנאי**. שזירה: בעל העסק א׳ לוחץ «הפעלה מחדש» על ד׳ (בקשה איטית / לשונית שנייה); בינתיים ד׳ הופעל/ה,
קודם/ה לבעלים, וא׳ העביר/ה את הבעלות והוריד/ה את עצמו/ה ⇒ הבקשה הישנה נכתבת ⇒ ד׳ חוזר/ת ל-staff ⇒
**אפס בעלים פעילים** — בדיוק האינווריאנט ש-587 סגר. הצעה: `WHERE id=? AND active=0`.
"""
import contextlib

from app.users import Users

PW = "correct-horse-battery-9"


def _owners(svc):
    return svc.db.one("SELECT COUNT(*) c FROM users WHERE role='owner' AND active=1")["c"]


def test_587_normal_handover_still_works(svc):
    u = Users(svc.db, svc.clock)
    u.create("a@s.example", "א", PW)
    u.create("d@s.example", "ד", PW, role="staff")
    did = svc.db.one("SELECT id FROM users WHERE email='d@s.example'")["id"]
    u.set_role_id(did, "owner")
    u.set_role("a@s.example", "staff")
    assert _owners(svc) == 1


def test_stale_reactivate_cannot_demote_last_owner(svc, monkeypatch):
    u = Users(svc.db, svc.clock)
    u.create("a@s.example", "א", PW)
    u.create("d@s.example", "ד", PW, role="staff")
    did = svc.db.one("SELECT id FROM users WHERE email='d@s.example'")["id"]
    u.deactivate("d@s.example")
    # מנהל 589: ה-hook עוטף גם x וגם update — כך הבדיקה נכשלת על הקוד הישן (x לא מותנה) ועוברת על המתוקן
    fired = []

    def wrap(name):
        real = getattr(svc.db, name)

        def hook(sql, *a, **k):
            if sql.startswith("UPDATE users SET active=1") and not fired:
                fired.append(1)   # בקשה ישנה שכבר קראה «מושבת» — בינתיים הכול קרה בלשונית אחרת
                real(sql, *a, **k)
                u.set_role_id(did, "owner")
                u.set_role("a@s.example", "staff")
            return real(sql, *a, **k)
        monkeypatch.setattr(svc.db, name, hook)
    wrap("x")
    wrap("update")
    with contextlib.suppress(ValueError):
        u.reactivate_id(did)
    assert fired
    assert _owners(svc) >= 1
