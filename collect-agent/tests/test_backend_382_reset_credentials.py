"""גבי backend · מבקר 382 ZZZZ 🟠 — מסלול שחזור לסיסמה/TOTP (`Users.reset_credentials` + CLI `reset`).

לפני: עובד/ת (כולל בעל העסק היחיד) ששכח/ה סיסמה או איבד/ה טלפון — נעול/ה לתמיד; `create` על מייל קיים
נכשל ואין `SET pw_hash`/`SET totp_secret` בשום מקום. אחרי: איפוס מהשרת בלבד מנפיק סיסמה + סוד TOTP חדשים,
מוחק סשנים ונעילות, נרשם ב-audit (פסאודונים) וביומן השלילות — ושחזור גיבוי ישן לא מחייה את הפרטים הישנים.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import timedelta

import pytest

from app import restore_guard, totp
from app.backup import create_backup, restore_backup
from app.db import DB
from app.users import Users, token_hash
from tests.test_backup import _box

PW = "correct-horse-battery-9"
NEW_PW = "new-horse-battery-10"


def _code(sec, clock):
    return totp.code_at(sec, clock().timestamp())


def _setup(db, clock):
    u = Users(db, clock)
    owner = u.create("a@s.example", "א", PW)
    staff = u.create("s@s.example", "ס", PW, role="staff")
    return u, owner, staff


def test_sole_owner_locked_out_can_recover(svc, clock):
    """בעל העסק היחיד איבד את הטלפון: הקוד מהסוד הישן לא עובד, האיפוס מחזיר אותו/ה פנימה."""
    u, owner, _ = _setup(svc.db, clock)
    old = owner["totp_secret"]
    out = u.reset_credentials("A@S.example ", NEW_PW)
    assert out["email"] == "a@s.example" and out["role"] == "owner" and out["active"]
    assert out["totp_secret"] != old and out["otpauth"].startswith("otpauth://")
    assert u.login("a@s.example", PW, _code(old, clock)) is None              # הסיסמה הישנה מתה
    assert u.login("a@s.example", NEW_PW, _code(old, clock)) is None          # הסוד הישן (הטלפון שנגנב) מת
    tok = u.login("a@s.example", NEW_PW, _code(out["totp_secret"], clock))
    assert tok and u.is_owner(tok)


def test_reset_kills_sessions_and_locks(svc, clock):
    u, _, staff = _setup(svc.db, clock)
    sid = svc.db.one("SELECT id FROM users WHERE email='s@s.example'")["id"]
    svc.db.x("INSERT INTO sessions VALUES(?,?,?)",
             (token_hash("thief"), sid, (clock() + timedelta(hours=12)).isoformat()))
    for _ in range(6):                                  # נעילת (מייל, IP) אחרי 5 כשלונות
        u.login("s@s.example", "wrong-password-xx", "000000", ip="1.2.3.4")
    assert u.ip_locked_for("s@s.example", "1.2.3.4") > 0
    out = u.reset_credentials("s@s.example", NEW_PW, actor="cli")
    assert u.actor("thief") is None
    assert u.ip_locked_for("s@s.example", "1.2.3.4") == 0
    assert u.login("s@s.example", NEW_PW, _code(out["totp_secret"], clock), ip="1.2.3.4")
    row = svc.db.one("SELECT detail, actor FROM audit WHERE action='team_credentials_reset'")
    assert json.loads(row["detail"]) == {"user": sid} and row["actor"] == "cli"
    assert "s@s.example" not in row["detail"]                                # פסאודונים בלבד


def test_reset_keeps_role_and_inactive_stays_inactive(svc, clock):
    u, _, _ = _setup(svc.db, clock)
    u.deactivate("s@s.example")
    out = u.reset_credentials("s@s.example", NEW_PW)
    assert out["active"] is False and out["role"] == "staff"
    assert u.login("s@s.example", NEW_PW, _code(out["totp_secret"], clock)) is None   # השבתה נשמרת
    assert svc.db.one("SELECT active, role FROM users WHERE email='s@s.example'")["active"] == 0


@pytest.mark.parametrize(("email", "pw", "exc"), [
    ("nobody@s.example", NEW_PW, KeyError), ("s@s.example", "short", ValueError)])
def test_reset_rejects(svc, clock, email, pw, exc):
    u, _, _ = _setup(svc.db, clock)
    before = svc.db.one("SELECT pw_hash, totp_secret FROM users WHERE email='s@s.example'")
    with pytest.raises(exc):
        u.reset_credentials(email, pw)
    after = svc.db.one("SELECT pw_hash, totp_secret FROM users WHERE email='s@s.example'")
    assert dict(before) == dict(after)


def test_beta_without_key_refuses(svc, clock, monkeypatch):
    u, _, _ = _setup(svc.db, clock)
    monkeypatch.setenv("REQUIRE_USER_LOGIN", "1")
    u.box = None
    with pytest.raises(ValueError, match="מפתח הצפנה"):
        u.reset_credentials("s@s.example", NEW_PW)


def test_encrypted_secret_with_box(svc, clock):
    u = Users(svc.db, clock, box=_box())
    u.create("a@s.example", "א", PW)
    out = u.reset_credentials("a@s.example", NEW_PW)
    stored = svc.db.one("SELECT totp_secret FROM users")["totp_secret"]
    assert out["totp_secret"] not in stored                                   # מוצפן במנוחה
    assert u.login("a@s.example", NEW_PW, _code(out["totp_secret"], clock))


def test_ledger_records_fingerprint_not_secret(svc, clock):
    u, _, _ = _setup(svc.db, clock)
    out = u.reset_credentials("s@s.example", NEW_PW)
    raw = open(os.environ["REVOCATION_LEDGER"], encoding="utf-8").read()
    assert NEW_PW not in raw and out["totp_secret"] not in raw and "s@s.example" not in raw
    rows = [r for r in restore_guard.revocations_read() if r["kind"] == "user_creds"]
    assert rows and rows[-1]["key"] == restore_guard.user_key("s@s.example") and len(rows[-1]["fp"]) == 64


def test_restore_of_old_backup_does_not_revive_old_credentials(tmp_path, clock):
    """גיבוי מלפני האיפוס: הסיסמה+הסוד הישנים (טלפון שנגנב) לא חוזרים לתוקף; האיפוס מהשרת משחרר."""
    db = DB(str(tmp_path / "live.db"))
    u, _, staff = _setup(db, clock)
    box = _box()
    bk = create_backup(db.conn, tmp_path / "b.gbk", box)
    u.reset_credentials("s@s.example", NEW_PW)
    dest = restore_backup(bk, tmp_path / "r.db", box)
    r = Users(DB(str(dest)), clock)
    assert r.login("s@s.example", PW, _code(staff["totp_secret"], clock)) is None
    rdb = DB(str(dest))
    detail = rdb.one("SELECT detail FROM audit WHERE action='restore_revocations' ORDER BY id DESC LIMIT 1")
    assert json.loads(detail["detail"])["creds_stale"] == 1
    # הבעלים לא נפגע (לא אופס) — ממשיך להיכנס כרגיל
    owner_sec = rdb.one("SELECT totp_secret FROM users WHERE email='a@s.example'")["totp_secret"]
    assert r.login("a@s.example", PW, _code(owner_sec, clock))
    out = r.reset_credentials("s@s.example", "third-horse-battery-11")
    assert r.login("s@s.example", "third-horse-battery-11", _code(out["totp_secret"], clock))


def test_restore_of_backup_taken_after_reset_untouched(tmp_path, clock):
    db = DB(str(tmp_path / "live.db"))
    u, _, _ = _setup(db, clock)
    out = u.reset_credentials("s@s.example", NEW_PW)
    box = _box()
    bk = create_backup(db.conn, tmp_path / "b.gbk", box)
    dest = restore_backup(bk, tmp_path / "r.db", box)
    assert Users(DB(str(dest)), clock).login("s@s.example", NEW_PW, _code(out["totp_secret"], clock))


def test_cli_reset(tmp_path):
    db_path = tmp_path / "cli.db"
    env = {**os.environ, "DB_PATH": str(db_path), "USER_PASSWORD": PW}
    env.pop("REQUIRE_USER_LOGIN", None)
    def run(*a):
        return subprocess.run([sys.executable, "-m", "app.users", *a], env=env,  # noqa: S603 — קלט קבוע של הבדיקה
                              capture_output=True, text=True, check=False)
    assert run("a@s.example", "א").returncode == 0
    env["USER_PASSWORD"] = NEW_PW
    res = run("reset", "a@s.example")
    assert res.returncode == 0 and "totp_secret" in res.stdout, res.stderr
    miss = run("reset", "nobody@s.example")
    assert miss.returncode != 0 and "אין משתמש כזה" in miss.stderr
