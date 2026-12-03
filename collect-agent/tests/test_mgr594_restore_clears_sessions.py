"""גבי מנהל 594 · סגירת AAAAA 🟠 (מבקר 383) — שחזור מגיבוי לא מחייה סשנים.

הגיבוי מעתיק את `sessions`; לפני התיקון סשן שנסגר ב-logout אחרי הגיבוי חזר לתוקף אחרי שחזור (עד 12 שעות).
עכשיו `restore_backup` מוחק את כל הסשנים ביעד (`restore_guard.sessions_clear`) ⇒ כולם נכנסים מחדש.
"""
import sqlite3
from datetime import timedelta

from app import restore_guard
from app.backup import create_backup, main, restore_backup
from app.db import DB
from app.users import Users, token_hash
from tests.test_backup import _box

PW = "correct-horse-battery-9"


def _live(tmp_path, clock):
    db = DB(str(tmp_path / "live.db"))
    u = Users(db, clock)
    u.create("a@s.example", "א", PW)
    u.create("s@s.example", "ס", PW, role="staff")
    toks = {}
    for email in ("a@s.example", "s@s.example"):
        uid = db.one("SELECT id FROM users WHERE email=?", (email,))["id"]
        toks[email] = f"tok-{email}"
        db.x("INSERT INTO sessions VALUES(?,?,?)",
             (token_hash(toks[email]), uid, (clock() + timedelta(hours=12)).isoformat()))
    return db, u, toks


def test_all_sessions_cleared_and_reported(tmp_path, clock):
    db, u, toks = _live(tmp_path, clock)
    box = _box()
    out = create_backup(db.conn, tmp_path / "b.gbk", box)
    rep: dict = {}
    dest = restore_backup(out, tmp_path / "r.db", box, report=rep)
    assert rep["sessions_cleared"] == 2
    r = DB(str(dest))
    assert r.one("SELECT COUNT(*) c FROM sessions")["c"] == 0
    ru = Users(r, clock)
    assert all(ru.actor(t) is None for t in toks.values())   # גם הבעלים — נכנסים מחדש
    # הכניסה עצמה עובדת אחרי השחזור (המשתמשים לא נפגעו)
    assert r.one("SELECT COUNT(*) c FROM users WHERE active=1")["c"] == 2


def test_live_db_untouched(tmp_path, clock):
    db, u, toks = _live(tmp_path, clock)
    box = _box()
    out = create_backup(db.conn, tmp_path / "b.gbk", box)
    restore_backup(out, tmp_path / "r.db", box)
    assert u.actor(toks["a@s.example"]) is not None   # ה-DB החי לא נוגע


def test_sessions_clear_without_table():
    conn = sqlite3.connect(":memory:")
    assert restore_guard.sessions_clear(conn) == 0
    conn.execute("CREATE TABLE sessions(token TEXT, user_id INT, expires TEXT)")
    conn.execute("INSERT INTO sessions VALUES('x',1,'z')")
    assert restore_guard.sessions_clear(conn) == 1
    assert conn.execute("SELECT COUNT(*) FROM sessions").fetchone()[0] == 0


def test_cli_prints_sessions_line(tmp_path, clock, monkeypatch, capsys):
    db, u, toks = _live(tmp_path, clock)
    box = _box()
    out = create_backup(db.conn, tmp_path / "b.gbk", box)
    monkeypatch.setattr("app.backup.SecretBox.from_env", classmethod(lambda cls: box))
    assert main(["backup", "restore", str(out), str(tmp_path / "r.db")]) == 0
    assert "2 סשנים פתוחים נסגרו" in capsys.readouterr().out
