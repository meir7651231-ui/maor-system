"""מבקר 492 · BBBBBBBBBB: יומן השלילות מוגדר אבל הקובץ חסר ⇒ השחזור שותק, כאילו לא היו שלילות מאז הגיבוי.

`restore_guard.revocation_path` נגזר אוטומטית מ-`OPTOUT_LEDGER` (`<optout>.revocations`) או מ-`REVOCATION_LEDGER`.
`revocations_read` מחזיר [] כשהקובץ לא קיים ⇒ `restore_backup` מעביר dict של אפסים ⇒ `mark_restored` לא כותב
שום אזהרה (בלי יומן בכלל — יש «⚠️ אין יומן שלילות … בדקו ידנית»), וה-CLI מדפיס «0 השבתות … הוחזרו» ב-stdout.
שחזור בשרת חדש שאליו הועתק רק יומן ההסרות, או נתיב שגוי ⇒ עובדות שהושבתו חוזרות, השהיות קטין/פטירה/מחלוקת
ועצירות משפטיות נמחקות, וכרטיס העצירה לא אומר לבדוק. יומן ההסרות באותו מצב כן מזהיר (0 שורות ⇒ «⚠️ אין יומן»).
מצופה: נתיב מוגדר שהקובץ בו חסר ⇒ אזהרה מפורשת בכרטיס העצירה (כמו בלי יומן), לא שקט.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from app.backup import create_backup, restore_backup
from app.db import DB
from app.secretbox import SecretBox, generate_key


def _restore_card(svc, tmp_path, env):
    box = SecretBox.from_spec(f"k1:{generate_key()}")
    svc.sync()
    bk = create_backup(svc.db.conn, tmp_path / "b.gbk", box)
    out = DB(str(restore_backup(bk, tmp_path / "r.db", box, env=env, ledger="")))
    return " ".join(r["body"] for r in out.q("SELECT body FROM messages WHERE needs_owner=1"))


def test_no_ledger_configured_warns_control(svc, tmp_path):
    assert "REVOCATION_LEDGER" in _restore_card(svc, tmp_path, {})


def test_configured_but_missing_revocation_ledger_warns(svc, tmp_path):
    env = {"REVOCATION_LEDGER": str(tmp_path / "missing.revocations")}   # הקובץ לא הועתק לשרת החדש
    assert "REVOCATION_LEDGER" in _restore_card(svc, tmp_path, env)


# ---- מנהל 748: BBBBBBBBBB נסגר — נתיב מוגדר שאין בו קובץ ⇒ אזהרה מפורשת, לא אפסים שקטים ----

def _restore(svc, tmp_path, env, ledger=""):
    box = SecretBox.from_spec(f"k1:{generate_key()}")
    svc.sync()
    bk = create_backup(svc.db.conn, tmp_path / "b.gbk", box)
    rep: dict = {}
    out = DB(str(restore_backup(bk, tmp_path / "r.db", box, env=env, ledger=ledger, report=rep)))
    card = " ".join(r["body"] for r in out.q("SELECT body FROM messages WHERE needs_owner=1"))
    return card, rep


def test_missing_card_names_file_and_manual_checks(svc, tmp_path):
    card, rep = _restore(svc, tmp_path, {"REVOCATION_LEDGER": str(tmp_path / "gone.revocations")})
    assert "מוגדר אבל הקובץ לא נמצא" in card and "gone.revocations" in card
    assert str(tmp_path) not in card                      # רק שם הקובץ בכרטיס, לא הנתיב המלא בשרת
    for must in ("צוות ותפקידים", "סוד-מסירה", "קטין/פטירה/מחלוקת", "«שולם»"):
        assert must in card                               # אותן בדיקות ידניות כמו בלי יומן
    assert "יומן השלילות הוחל" not in card
    assert rep["revocations"] is None and rep["revocation_missing"].endswith("gone.revocations")


def test_missing_auto_derived_from_optout_ledger_warns(svc, tmp_path):
    opt = tmp_path / "optout.jsonl"                        # יומן ההסרות הועתק, ה-.revocations שלידו לא
    opt.write_text("", encoding="utf-8")
    card, rep = _restore(svc, tmp_path, {"OPTOUT_LEDGER": str(opt)}, ledger=str(opt))
    assert "optout.jsonl.revocations" in card and rep["revocations"] is None


def test_path_is_directory_warns(svc, tmp_path):
    d = tmp_path / "dir.revocations"
    d.mkdir()
    card, rep = _restore(svc, tmp_path, {"REVOCATION_LEDGER": str(d)})
    assert "מוגדר אבל הקובץ לא נמצא" in card and rep["revocation_missing"] == str(d)


def test_existing_empty_ledger_is_not_a_warning(svc, tmp_path):
    led = tmp_path / "ok.revocations"                      # קובץ קיים וריק = באמת לא היו שלילות
    led.write_text("", encoding="utf-8")
    card, rep = _restore(svc, tmp_path, {"REVOCATION_LEDGER": str(led)})
    assert "REVOCATION_LEDGER" not in card
    assert rep["revocation_missing"] is None and rep["revocations"]["users_off"] == 0


def test_existing_ledger_still_applied(svc, tmp_path):
    from app import restore_guard
    led = tmp_path / "ok.revocations"
    led.write_text(json.dumps({"kind": "user_off", "key": restore_guard.user_key("nobody@example.com"),
                               "at": "2026-12-01T10:00:00+02:00"}) + "\n", encoding="utf-8")
    card, rep = _restore(svc, tmp_path, {"REVOCATION_LEDGER": str(led)})
    assert rep["revocations"] is not None and "לא נמצא" not in card


def test_no_ledger_configured_report_has_no_missing(svc, tmp_path):
    card, rep = _restore(svc, tmp_path, {})
    assert rep["revocation_missing"] is None and "⚠️ אין יומן שלילות" in card


def test_cli_restore_warns_on_stderr(svc, tmp_path):
    key = f"k1:{generate_key()}"
    svc.sync()
    bk = create_backup(svc.db.conn, tmp_path / "c.gbk", SecretBox.from_spec(key))
    env = {**os.environ, "COLLECT_MASTER_KEYS": key, "REVOCATION_LEDGER": str(tmp_path / "nope.revocations")}
    env.pop("OPTOUT_LEDGER", None)
    r = subprocess.run([sys.executable, "-m", "app.backup", "restore", str(bk), str(tmp_path / "cli.db")],  # noqa: S603
                       cwd=Path(__file__).resolve().parents[1], env=env, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert "הקובץ לא נמצא" in r.stderr and "nope.revocations" in r.stderr and "בדקו ידנית" in r.stderr
    assert "יומן שלילות: 0" not in r.stdout
