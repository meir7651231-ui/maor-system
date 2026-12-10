"""מבקר 493 · CCCCCCCCCC: הייצוא העסקי המלא (/export, תנאי השימוש §9 / DPA 4.3) בלי טבלת הצוות ⇒ יומן ביקורת חסר-משמעות.

`service.business_export` עובר רק על `_BUSINESS_EXPORT_TABLES`, ו-`users` לא ברשימה. רשימת ההחרגות שבקובץ (`note`)
מונה סודות, טוקנים, גיבובי הסרה ופרטי «מספר שגוי» — לא את הצוות. יומן הביקורת שמיוצא «מלא» מלא ב-`actor`
מסוג «user:N» (מי אישר תזכורת, מי סימן «שולם», מי פתח/סגר בקשת עיון), אבל אין בייצוא שום מיפוי ממזהה לאדם —
בסיום התקשרות העסק לא יכול לדעת מי מהצוות עשה מה. מצופה: הצוות (מזהה, מייל, שם, תפקיד, פעיל, נוצר) בייצוא, בלי
`pw_hash` / `totp_secret`; או החרגה מתועדת ב-`note`.
"""
from __future__ import annotations

import json

from app.users import Users

PW = "correct-horse-battery-9"


def test_business_export_maps_audit_actors_to_team(svc):
    u = Users(svc.db, svc.clock)
    u.create("owner@biz.example", "בעל העסק", PW)
    u.create("staff@biz.example", "דנה", PW)
    staff_id = next(r["id"] for r in u.listing() if r["email"] == "staff@biz.example")
    svc.sync()
    svc.audit(f"user:{staff_id}", "invoice_mark_paid", {"invoice": 1})   # פעולה של עובדת שנרשמה ביומן
    out = svc.business_export()
    assert any(a["actor"] == f"user:{staff_id}" for a in out["audit"])
    team = out.get("users") or []
    assert any(r.get("id") == staff_id and r.get("email") == "staff@biz.example" for r in team), sorted(out)
    assert all("pw_hash" not in r and "totp_secret" not in r for r in team)


# ───────── מנהל 749: הרחבות לתיקון ─────────
def _team(svc):
    u = Users(svc.db, svc.clock)
    u.create("owner@biz.example", "בעל העסק", PW)
    u.create("staff@biz.example", "דנה", PW)
    return u


def test_team_export_is_allowlist_without_secrets(svc):
    u = _team(svc)
    row = svc.db.one("SELECT pw_hash, totp_secret FROM users WHERE email='staff@biz.example'")
    out = svc.business_export()
    assert {frozenset(r) for r in out["users"]} == {
        frozenset({"id", "actor", "email", "name", "role", "active", "created_at"})}
    text = json.dumps(out, ensure_ascii=False)
    assert row["pw_hash"] not in text and row["totp_secret"] not in text
    roles = {r["email"]: r["role"] for r in out["users"]}
    assert roles == {"owner@biz.example": "owner", "staff@biz.example": "staff"}
    assert all(r["actor"] == f"user:{r['id']}" for r in out["users"])
    assert len(u.listing()) == len(out["users"])


def test_team_export_new_column_not_exported(svc):
    _team(svc)
    svc.db.x("ALTER TABLE users ADD COLUMN recovery_secret TEXT")
    svc.db.x("UPDATE users SET recovery_secret='TOP-SECRET-XYZ'")
    assert "TOP-SECRET-XYZ" not in json.dumps(svc.business_export(), ensure_ascii=False)


def test_team_export_includes_deactivated_staff(svc):
    _team(svc)
    svc.db.x("UPDATE users SET active=0 WHERE email='staff@biz.example'")
    team = svc.business_export()["users"]
    assert [r["active"] for r in team if r["email"] == "staff@biz.example"] == [False]


def test_team_export_without_users_table_or_role_column(svc):
    svc.db.x("DROP TABLE IF EXISTS sessions")
    svc.db.x("DROP TABLE IF EXISTS users")
    assert svc.business_export()["users"] == []
    svc.db.x("CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT, name TEXT, pw_hash TEXT, totp_secret TEXT, "
             "active INTEGER DEFAULT 1, created_at TEXT)")                   # מסד ישן, לפני עמודת role
    svc.db.x("INSERT INTO users (email, name, pw_hash, totp_secret, created_at) "
             "VALUES ('a@b.example','א','h','t','2026-01-01')")
    team = svc.business_export()["users"]
    assert team[0]["role"] is None and team[0]["email"] == "a@b.example" and "pw_hash" not in team[0]


def test_export_note_and_audit_count_mention_team(svc):
    _team(svc)
    out = svc.business_export()
    assert "הצוות" in out["note"] and "user:N" in out["note"]
    row = svc.db.one("SELECT detail FROM audit WHERE action='business_export' ORDER BY id DESC LIMIT 1")
    d = json.loads(row["detail"])
    assert d["users"] == 2
