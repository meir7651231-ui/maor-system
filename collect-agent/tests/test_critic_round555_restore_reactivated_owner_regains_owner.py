"""מבקר סבב 555 (🔴, גבייה סוכן): שותף/ה שהוסר/ה מבעלות דרך «השבתה ⇒ הפעלה-מחדש» חוזר/ת **בעלים** אחרי שחזור גיבוי.

[מאומת] `Users.reactivate_id` (מנהל 329) מחזיר מושבת/ת «**תמיד כעובד** — גם מי שהיה בעל העסק לפני ההשבתה» ⇒
`UPDATE users SET active=1, role='staff'`. אבל ליומן השלילות נרשם רק `user_on` — לא `user_demote`. ב-`deactivate`
נרשם רק `user_off`. ⇒ ביומן של B: user_off, user_on (המצב האחרון = פעיל/ה), ואין שום שורת הורדה.
תרחיש: A ו-B בעלים; גיבוי; A משבית/ה את B ומפעיל/ה מחדש (B עכשיו עובד/ת — הדרך שהממשק מציע להוריד בעלים לא-פעיל
או «לאפס» שותף שעזב). שחזור הגיבוי ⇒ `restore_guard.revocations_apply` רואה off[B]=False ואין demote[B] ⇒ לא נוגע ⇒
B **owner, active** — הרשאת בעלים (שחרור עצירות, צוות, ייצוא, הגדרות) שהוסרה חוזרת בשקט, בלי שורה בהודעת העצירה.
בקרה: הורדה ישירה (`set_role_id(B, 'staff')` ⇒ user_demote) ⇒ אחרי שחזור B נשאר/ת staff ✓.
מצופה: הפעלה-מחדש של מי שהיה/ה owner רושמת גם `user_demote` (או `revocations_apply` מתייחס ל-user_on כהחזרה
כ-staff) ⇒ אחרי שחזור B staff.
רכיב: app/users.py → `reactivate_id` (רק `_revoke("user_on")`) / `deactivate` ;
app/restore_guard.py → `revocations_apply`.
"""
from __future__ import annotations

from app.backup import create_backup, restore_backup
from app.db import DB
from app.users import Users
from tests.test_backup import _box

PW = "correct-horse-battery-9"


def _two_owners(tmp_path, clock):
    db = DB(str(tmp_path / "live.db"))
    u = Users(db, clock)
    u.create("a@s.example", "א", PW)
    u.create("b@s.example", "ב", PW, role="owner")
    box = _box()
    out = create_backup(db.conn, tmp_path / "b.gbk", box)
    bid = db.one("SELECT id FROM users WHERE email='b@s.example'")["id"]
    return db, u, box, out, bid


def _b_after_restore(tmp_path, clock, box, out):
    rdb = DB(str(restore_backup(out, tmp_path / "r.db", box)))
    return rdb.one("SELECT role, active FROM users WHERE email='b@s.example'")


def test_control_direct_demote_survives_restore(tmp_path, clock):
    db, u, box, out, bid = _two_owners(tmp_path, clock)
    u.set_role_id(bid, "staff", actor="user:1")
    assert _b_after_restore(tmp_path, clock, box, out)["role"] == "staff"


def test_control_live_reactivate_is_staff(tmp_path, clock):
    db, u, box, out, bid = _two_owners(tmp_path, clock)
    u.deactivate_id(bid, actor="user:1")
    u.reactivate_id(bid, actor="user:1")
    assert db.one("SELECT role FROM users WHERE id=?", (bid,))["role"] == "staff"


def test_reactivated_former_owner_stays_staff_after_restore(tmp_path, clock):
    db, u, box, out, bid = _two_owners(tmp_path, clock)
    u.deactivate_id(bid, actor="user:1")
    u.reactivate_id(bid, actor="user:1")
    row = _b_after_restore(tmp_path, clock, box, out)
    assert row["active"] == 1
    assert row["role"] == "staff"


def test_reactivated_staff_not_marked_demoted(tmp_path, clock):
    """גבי backend 14.12: עובד/ת רגיל/ה שהושבת/ה והופעל/ה — אין `user_demote` (לא הייתה הורדה)."""
    from app import restore_guard
    db, u, box, out, bid = _two_owners(tmp_path, clock)
    u.create("s@s.example", "ס", PW, role="staff")
    sid = db.one("SELECT id FROM users WHERE email='s@s.example'")["id"]
    u.deactivate_id(sid, actor="user:1")
    u.reactivate_id(sid, actor="user:1")
    k = restore_guard.user_key("s@s.example")
    assert not [r for r in restore_guard.revocations_read() if r["key"] == k and r["kind"] == "user_demote"]


def test_reactivated_then_promoted_again_is_owner_after_restore(tmp_path, clock):
    """קידום מחדש אחרי ההפעלה (user_promote אחרון) ⇒ owner גם אחרי שחזור — המצב האחרון ביומן קובע."""
    db, u, box, out, bid = _two_owners(tmp_path, clock)
    u.deactivate_id(bid, actor="user:1")
    u.reactivate_id(bid, actor="user:1")
    u.set_role_id(bid, "owner", actor="user:1")
    row = _b_after_restore(tmp_path, clock, box, out)
    assert row["active"] == 1 and row["role"] == "owner"
