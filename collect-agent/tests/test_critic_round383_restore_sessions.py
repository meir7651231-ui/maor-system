"""גבי מבקר סבב 383 · AAAAA 🟠 — שחזור מגיבוי מחייה סשנים שנסגרו (תחום: שחזור × זהויות).

`app/backup.py` → `create_backup`/`restore_backup` מעתיקים את כל ה-DB, כולל טבלת `sessions`, והשחזור לא מנקה
אותה. `restore_guard.revocations_apply` מוחק סשנים רק של מי שהושבת/הורד מאז הגיבוי. ⇒ סשן שבעליו/בעלתו
**התנתק/ה** מאז הגיבוי (מחשב משותף, מכשיר שנגנב — `logout` הוא הדרך היחידה לבטל סשן בודד) חוזר לתוקף
אחרי שחזור, כל עוד לא עברו 12 שעות (`SESSION_HOURS`) מהכניסה. שחזור קורה בדיוק אחרי תקלה/אירוע.
נבדק ✓: עובד/ת שהושבת/ה אחרי הגיבוי — מושבת/ת גם אחרי השחזור והסשן נמחק (288א). הצעה: השחזור מוחק את
כל `sessions` (וגם `login_locks` נשארים — רק מחמיר) ⇒ כולם נכנסים מחדש עם סיסמה+TOTP.
"""
from datetime import timedelta

import pytest

from app.backup import create_backup, restore_backup
from app.db import DB
from app.users import Users, token_hash
from tests.test_backup import _box

PW = "correct-horse-battery-9"


def _live(tmp_path, clock):
    db = DB(str(tmp_path / "live.db"))
    u = Users(db, clock)
    u.create("a@s.example", "א", PW)
    u.create("s@s.example", "ס", PW, role="staff")
    sid = db.one("SELECT id FROM users WHERE email='s@s.example'")["id"]
    tok = "stolen-laptop-token"
    db.x("INSERT INTO sessions VALUES(?,?,?)",
         (token_hash(tok), sid, (clock() + timedelta(hours=12)).isoformat()))
    return db, u, tok


def test_deactivated_after_backup_stays_out(tmp_path, clock):
    db, u, tok = _live(tmp_path, clock)
    box = _box()
    out = create_backup(db.conn, tmp_path / "b.gbk", box)
    u.deactivate("s@s.example")
    dest = restore_backup(out, tmp_path / "r.db", box)
    assert Users(DB(str(dest)), clock).actor(tok) is None


@pytest.mark.xfail(strict=True, reason="AAAAA: sessions משוחזרת מהגיבוי — סשן שנסגר ב-logout חוזר לתוקף")
def test_logged_out_session_not_revived_by_restore(tmp_path, clock):
    db, u, tok = _live(tmp_path, clock)
    box = _box()
    out = create_backup(db.conn, tmp_path / "b.gbk", box)
    u.logout(tok)                       # «התנתקות» מהמחשב שנגנב
    assert u.actor(tok) is None
    dest = restore_backup(out, tmp_path / "r.db", box)
    assert Users(DB(str(dest)), clock).actor(tok) is None
