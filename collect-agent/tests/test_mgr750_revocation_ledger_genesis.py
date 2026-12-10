"""מנהל 750 («הבא» של 748): יומן השלילות נוצר כבר בעליית השירות, עם שורת ``genesis``.

עד עכשיו הקובץ נוצר רק בשלילה הראשונה ⇒ עסק שמעולם לא השבית עובדת קיבל בשחזור את אזהרת «הקובץ לא נמצא» אף שאין
מה לשחזר, ולא היה אפשר להבחין בין «עוד לא נוצר» ל«לא הועתק». יצירה ריקה בעלייה לבדה הייתה פותחת חור הפוך: שרת חדש
שעלה פעם אחת לפני השחזור ⇒ קובץ ריק ⇒ «0 הוחזרו» בשקט (בדיוק מה ש-748 סגר). לכן הקובץ נפתח בשורת ``genesis`` עם
מועד היצירה, והשחזור מזהיר כשהיומן נוצר אחרי הפעילות האחרונה שבגיבוי.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from app import restore_guard
from app.backup import create_backup, restore_backup
from app.config import SafetyError
from app.db import DB
from app.main import create_app
from app.secretbox import SecretBox, generate_key
from tests.conftest import OWNER_TOKEN

BEFORE = "2026-11-01T09:00:00+02:00"   # לפני שעון הבדיקות (8.11.2026 10:00)
AFTER = "2026-12-10T09:00:00+02:00"    # אחריו — «שרת חדש»


def _restore(svc, tmp_path, env):
    box = SecretBox.from_spec(f"k1:{generate_key()}")
    svc.sync()
    bk = create_backup(svc.db.conn, tmp_path / "b.gbk", box)
    rep: dict = {}
    out = DB(str(restore_backup(bk, tmp_path / "r.db", box, env=env, ledger="", report=rep)))
    card = " ".join(r["body"] for r in out.q("SELECT body FROM messages WHERE needs_owner=1"))
    return card, rep


# ---------- revocation_ensure ----------

def test_ensure_creates_with_genesis_line_and_0600(tmp_path):
    p = tmp_path / "r.jsonl"
    env = {"REVOCATION_LEDGER": str(p)}
    assert restore_guard.revocation_ensure(AFTER, env) == "created"
    assert json.loads(p.read_text(encoding="utf-8")) == {"kind": "genesis", "at": AFTER}
    assert (p.stat().st_mode & 0o777) == 0o600
    assert restore_guard.revocation_missing(env) is None
    assert restore_guard.revocations_read(env) == []          # genesis אינה שלילה
    assert restore_guard.revocation_genesis(env) == AFTER


def test_ensure_never_touches_existing_ledger(tmp_path):
    p = tmp_path / "r.jsonl"
    row = json.dumps({"kind": "user_off", "key": "k", "at": BEFORE}) + "\n"
    p.write_text(row, encoding="utf-8")
    env = {"REVOCATION_LEDGER": str(p)}
    assert restore_guard.revocation_ensure(AFTER, env) == "exists"
    assert p.read_text(encoding="utf-8") == row                # לא נדרס, לא נוספה שורת genesis
    assert restore_guard.revocation_genesis(env) is None


def test_ensure_off_derived_and_failed(tmp_path):
    assert restore_guard.revocation_ensure(AFTER, {}) == "off"
    opt = tmp_path / "optout.jsonl"
    assert restore_guard.revocation_ensure(AFTER, {"OPTOUT_LEDGER": str(opt)}) == "created"
    assert (tmp_path / "optout.jsonl.revocations").is_file()
    assert restore_guard.revocation_ensure(AFTER, {"REVOCATION_LEDGER": str(tmp_path / "no-dir" / "r")}) == "failed"
    d = tmp_path / "dir.revocations"
    d.mkdir()
    assert restore_guard.revocation_ensure(AFTER, {"REVOCATION_LEDGER": str(d)}) == "failed"
    link = tmp_path / "broken.link"
    link.symlink_to(tmp_path / "target-outside")
    assert restore_guard.revocation_ensure(AFTER, {"REVOCATION_LEDGER": str(link)}) == "failed"
    assert not (tmp_path / "target-outside").exists()          # לא נכתב דרך הקישור


def test_revoke_appends_after_genesis(tmp_path):
    env = {"REVOCATION_LEDGER": str(tmp_path / "r.jsonl")}
    restore_guard.revocation_ensure(BEFORE, env)
    assert restore_guard.revoke("user_off", "abc", at=AFTER, env=env) == "ok"
    assert [r["kind"] for r in restore_guard.revocations_read(env)] == ["user_off"]
    assert restore_guard.revocation_genesis(env) == BEFORE


@pytest.mark.parametrize("at", ["", "not-a-date", "2026-12-10T09:00:00", None, 5, {"x": 1}])
def test_bad_genesis_at_is_ignored(tmp_path, at):
    p = tmp_path / "r.jsonl"
    p.write_text(json.dumps({"kind": "genesis", "at": at}) + "\n", encoding="utf-8")
    assert restore_guard.revocation_genesis({"REVOCATION_LEDGER": str(p)}) is None


# ---------- שחזור ----------

def test_restore_ledger_older_than_backup_is_quiet(svc, tmp_path):
    env = {"REVOCATION_LEDGER": str(tmp_path / "r.jsonl")}
    restore_guard.revocation_ensure(BEFORE, env)               # השירות עלה ⇒ פעילות ⇒ גיבוי
    card, rep = _restore(svc, tmp_path, env)
    assert "REVOCATION_LEDGER" not in card
    assert rep["revocation_young"] is None and rep["revocation_missing"] is None
    assert rep["revocations"]["users_off"] == 0


def test_restore_ledger_created_after_backup_warns(svc, tmp_path):
    env = {"REVOCATION_LEDGER": str(tmp_path / "r.jsonl")}
    restore_guard.revocation_ensure(AFTER, env)                # שרת חדש שעלה פעם אחת לפני השחזור
    card, rep = _restore(svc, tmp_path, env)
    assert rep["revocation_young"] == AFTER and rep["revocations"] is not None
    assert "נוצר ב-10.12.2026" in card and "אחרי הפעילות האחרונה שבגיבוי" in card
    for must in ("צוות ותפקידים", "סוד-מסירה", "קטין/פטירה/מחלוקת", "«שולם»", "העתיקו"):
        assert must in card
    assert str(tmp_path) not in card


def test_restore_young_ledger_still_applies_its_rows(svc, tmp_path):
    from app.users import Users
    u = Users(svc.db, clock=svc.clock)
    u.create("owner@biz.example", "בעלים", "correct-horse-1")
    u.create("dana@biz.example", "דנה", "correct-horse-2")
    env = {"REVOCATION_LEDGER": str(tmp_path / "r.jsonl")}
    restore_guard.revocation_ensure(AFTER, env)
    restore_guard.revoke("user_off", restore_guard.user_key("dana@biz.example"), at=AFTER, env=env)
    card, rep = _restore(svc, tmp_path, env)
    assert rep["revocations"]["users_off"] == 1 and rep["revocation_young"] == AFTER
    assert "נוצר ב-10.12.2026" in card and "יומן השלילות הוחל: 1" in card


def test_restore_same_instant_as_last_audit_is_not_young(svc, tmp_path):
    svc.sync()
    svc.audit("system", "revocation_ledger_created", {})
    last = svc.db.one("SELECT at FROM audit ORDER BY id DESC LIMIT 1")[0]
    env = {"REVOCATION_LEDGER": str(tmp_path / "r.jsonl")}
    restore_guard.revocation_ensure(last, env)
    _, rep = _restore(svc, tmp_path, env)
    assert rep["revocation_young"] is None


def test_young_without_audit_rows_warns(tmp_path):
    import sqlite3
    env = {"REVOCATION_LEDGER": str(tmp_path / "r.jsonl")}
    restore_guard.revocation_ensure(BEFORE, env)
    conn = sqlite3.connect(":memory:")
    assert restore_guard.revocation_young(conn, env) == BEFORE          # בלי טבלת audit
    conn.execute("CREATE TABLE audit(id INTEGER PRIMARY KEY, at TEXT, actor TEXT, action TEXT, detail TEXT)")
    assert restore_guard.revocation_young(conn, env) == BEFORE          # טבלה ריקה
    conn.execute("INSERT INTO audit(at,actor,action) VALUES('garbage','x','y')")
    assert restore_guard.revocation_young(conn, env) == BEFORE          # מועד לא קריא
    conn.execute("INSERT INTO audit(at,actor,action) VALUES(?,'x','y')", (AFTER,))
    assert restore_guard.revocation_young(conn, env) is None


def test_legacy_ledger_without_genesis_unchanged(svc, tmp_path):
    led = tmp_path / "old.revocations"                         # יומן שנוצר בשלילה הראשונה, לפני 750
    led.write_text("", encoding="utf-8")
    card, rep = _restore(svc, tmp_path, {"REVOCATION_LEDGER": str(led)})
    assert "REVOCATION_LEDGER" not in card and rep["revocation_young"] is None


def test_cli_restore_warns_young_on_stderr(svc, tmp_path):
    key = f"k1:{generate_key()}"
    svc.sync()
    bk = create_backup(svc.db.conn, tmp_path / "c.gbk", SecretBox.from_spec(key))
    led = tmp_path / "new.revocations"
    restore_guard.revocation_ensure(AFTER, {"REVOCATION_LEDGER": str(led)})
    env = {**os.environ, "COLLECT_MASTER_KEYS": key, "REVOCATION_LEDGER": str(led)}
    env.pop("OPTOUT_LEDGER", None)
    r = subprocess.run([sys.executable, "-m", "app.backup", "restore", str(bk), str(tmp_path / "cli.db")],  # noqa: S603
                       cwd=Path(__file__).resolve().parents[1], env=env, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert "אחרי הפעילות האחרונה שבגיבוי" in r.stderr and AFTER in r.stderr


# ---------- עליית השירות ----------

def _deploy_env(monkeypatch, tmp_path, led):
    monkeypatch.delenv("DEMO", raising=False)
    monkeypatch.delenv("REAL_DATA_ALLOWED", raising=False)
    monkeypatch.delenv("OPTOUT_LEDGER", raising=False)
    monkeypatch.setenv("DB_PATH", str(tmp_path / "db.sqlite3"))
    monkeypatch.setenv("REVOCATION_LEDGER", str(led))


def test_startup_creates_ledger_and_audits_once(monkeypatch, tmp_path):
    led = tmp_path / "r.jsonl"
    _deploy_env(monkeypatch, tmp_path, led)
    app = create_app(owner_token=OWNER_TOKEN)
    first = led.read_text(encoding="utf-8")
    assert json.loads(first)["kind"] == "genesis"
    db = app.state.svc.db
    assert db.one("SELECT COUNT(*) FROM audit WHERE action='revocation_ledger_created'")[0] == 1
    # הגיבוי של השרת הזה לעולם לא «צעיר» מהיומן שלו
    assert restore_guard.revocation_young(db.conn, {"REVOCATION_LEDGER": str(led)}) is None
    create_app(owner_token=OWNER_TOKEN)                        # הפעלה מחדש ⇒ הקובץ לא משתנה, בלי audit נוסף
    assert led.read_text(encoding="utf-8") == first
    assert DB(str(tmp_path / "db.sqlite3")).one(
        "SELECT COUNT(*) FROM audit WHERE action='revocation_ledger_created'")[0] == 1


def test_startup_without_ledger_configured_is_unchanged(monkeypatch, tmp_path):
    _deploy_env(monkeypatch, tmp_path, tmp_path / "x")
    monkeypatch.delenv("REVOCATION_LEDGER")
    app = create_app(owner_token=OWNER_TOKEN)
    assert app.state.svc.db.one("SELECT COUNT(*) FROM audit WHERE action='revocation_ledger_created'")[0] == 0
    assert list(tmp_path.glob("*revocations*")) == []


def test_startup_unwritable_ledger_warns_without_real_data(monkeypatch, tmp_path, caplog):
    _deploy_env(monkeypatch, tmp_path, tmp_path / "no-dir" / "r.jsonl")
    with caplog.at_level("WARNING"):
        create_app(owner_token=OWNER_TOKEN)
    assert any("REVOCATION_LEDGER" in r.getMessage() for r in caplog.records)


def test_startup_unwritable_ledger_fails_closed_on_real_data(monkeypatch, tmp_path):
    _deploy_env(monkeypatch, tmp_path, tmp_path / "no-dir" / "r.jsonl")
    monkeypatch.setenv("REAL_DATA_ALLOWED", "1")
    monkeypatch.setenv("REQUIRE_USER_LOGIN", "1")
    monkeypatch.setenv("ACK_PLAINTEXT_DB", "1")
    monkeypatch.setenv("ACK_NO_OPTOUT_LEDGER", "1")
    monkeypatch.setenv("PAYMENT_LINK", "https://www.greeninvoice.co.il/pay/x")
    with pytest.raises(SafetyError, match="REVOCATION_LEDGER"):
        create_app(owner_token=OWNER_TOKEN)


def test_injected_service_does_not_create_ledger(svc, tmp_path, monkeypatch):
    led = tmp_path / "r.jsonl"
    monkeypatch.setenv("REVOCATION_LEDGER", str(led))
    create_app(svc, owner_token=OWNER_TOKEN)
    assert not led.exists()
