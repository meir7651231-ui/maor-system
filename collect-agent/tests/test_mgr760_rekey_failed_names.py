"""מנהל 760 («הבא» של 747, backend): פלט ה-rekey מפרט **אילו** גיבויים נכשלו, ו-`secret_rotation --backups`
נופל בהודעה מסודרת כשהתיקייה לא נקראת.

עד עכשיו `reencrypt_backups` החזיר רק מונה `failed`. מפעיל שראה `failed: 2` מתוך 30 גיבויים לא ידע אילו שניים
נשארו במפתח הישן — ולכן לא ידע אם הגיבוי של אתמול בר-שחזור אחרי הוצאת המפתח. בנוסף, ב-`python -m
app.secret_rotation --backups <dir>` תיקייה שלא נקראת זרקה `SecretError` (traceback) אחרי שהטוקנים ב-DB כבר סובבו.

עכשיו: `reencrypt_backups(dir, box, failures)` ממלא רשימה של (שם קובץ, סיבה); שני ה-CLI מדפיסים קובץ לשורה
ל-stderr. המילון המוחזר לא השתנה (אף בדיקה קיימת לא שונתה). ב-`secret_rotation`: ארגומנטים נבדקים לפני הנגיעה
ב-DB, וכשל תיקייה ⇒ SystemExit עם הודעה שאומרת שהטוקנים סובבו והגיבויים לא.
"""
from __future__ import annotations

import inspect
from pathlib import Path
from types import SimpleNamespace

import pytest

from app import backup, secret_rotation
from app.backup import (
    MAGIC,
    REKEY_LIST_MAX,
    REKEY_REASONS,
    create_backup,
    reencrypt_backups,
    rekey_failure_lines,
)
from app.secretbox import SecretBox, generate_key


def _deny(monkeypatch, bad):
    real = Path.read_text

    def read_text(self, *a, **kw):
        if self == bad:
            raise PermissionError(13, "Permission denied", str(self))
        return real(self, *a, **kw)

    monkeypatch.setattr(Path, "read_text", read_text)


def _mixed_dir(svc, tmp_path, monkeypatch):
    """4 קבצים: אחד תקין במפתח הישן, אחד שלא נקרא, אחד במפתח שלא ברשימה, אחד GBK1 פגום."""
    k1, k2, kx = generate_key(), generate_key(), generate_key()
    svc.sync()
    old = SecretBox.from_spec(f"k1:{k1}")
    create_backup(svc.db.conn, tmp_path / "gabi-20261101T000000Z.gbk", old)
    unreadable = create_backup(svc.db.conn, tmp_path / "gabi-20261102T000000Z.gbk", old)
    create_backup(svc.db.conn, tmp_path / "gabi-20261103T000000Z.gbk", SecretBox.from_spec(f"kx:{kx}"))
    (tmp_path / "gabi-20261104T000000Z.gbk").write_bytes(MAGIC.encode("ascii") + b"\xff\xfe")
    _deny(monkeypatch, unreadable)
    return f"k2:{k2},k1:{k1}"


def test_failures_list_names_each_failed_file_with_reason(svc, tmp_path, monkeypatch):
    spec = _mixed_dir(svc, tmp_path, monkeypatch)
    failures: list[tuple[str, str]] = []
    res = reencrypt_backups(tmp_path, SecretBox.from_spec(spec), failures)
    assert res == {"rotated": 1, "current": 0, "failed": 3}
    assert failures == [
        ("gabi-20261102T000000Z.gbk", "unreadable"),
        ("gabi-20261103T000000Z.gbk", "undecryptable"),
        ("gabi-20261104T000000Z.gbk", "corrupt"),
    ]
    assert {r for _n, r in failures} <= set(REKEY_REASONS)


def test_return_value_unchanged_without_failures_argument(svc, tmp_path, monkeypatch):
    """הקוראים הקיימים (בלי הארגומנט) מקבלים בדיוק את אותו מילון — בלי מפתח חדש."""
    spec = _mixed_dir(svc, tmp_path, monkeypatch)
    res = reencrypt_backups(tmp_path, SecretBox.from_spec(spec))
    assert res == {"rotated": 1, "current": 0, "failed": 3}
    assert set(res) == {"rotated", "current", "failed"}


def test_failures_count_always_matches_failed_counter(svc, tmp_path, monkeypatch):
    spec = _mixed_dir(svc, tmp_path, monkeypatch)
    failures: list[tuple[str, str]] = []
    res = reencrypt_backups(tmp_path, SecretBox.from_spec(spec), failures)
    assert len(failures) == res["failed"]
    # ריצה שנייה: המסובב כבר current, הנכשלים נכשלים שוב עם אותם שמות (אידמפוטנטי)
    again: list[tuple[str, str]] = []
    res2 = reencrypt_backups(tmp_path, SecretBox.from_spec(spec), again)
    assert res2 == {"rotated": 0, "current": 1, "failed": 3} and again == failures


def test_clean_run_leaves_failures_empty(svc, tmp_path):
    k1, k2 = generate_key(), generate_key()
    svc.sync()
    create_backup(svc.db.conn, tmp_path / "gabi-20261101T000000Z.gbk", SecretBox.from_spec(f"k1:{k1}"))
    (tmp_path / "notes.gbk").write_text("not a backup", encoding="ascii")   # קובץ זר — מדולג, לא כשל
    failures: list[tuple[str, str]] = []
    assert reencrypt_backups(tmp_path, SecretBox.from_spec(f"k2:{k2},k1:{k1}"), failures)["failed"] == 0
    assert failures == []


def test_write_failure_reported_as_write_failed_and_source_untouched(svc, tmp_path, monkeypatch):
    k1, k2 = generate_key(), generate_key()
    svc.sync()
    p = create_backup(svc.db.conn, tmp_path / "gabi-20261101T000000Z.gbk", SecretBox.from_spec(f"k1:{k1}"))
    before = p.read_bytes()

    def replace(_a, _b):
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(backup.os, "replace", replace)
    failures: list[tuple[str, str]] = []
    res = reencrypt_backups(tmp_path, SecretBox.from_spec(f"k2:{k2},k1:{k1}"), failures)
    assert res == {"rotated": 0, "current": 0, "failed": 1}
    assert failures == [(p.name, "write_failed")]
    assert p.read_bytes() == before
    assert [x.name for x in tmp_path.iterdir()] == [p.name]   # אין קובץ זמני יתום


def test_cli_rekey_prints_file_names_to_stderr(svc, tmp_path, monkeypatch, capsys):
    spec = _mixed_dir(svc, tmp_path, monkeypatch)
    monkeypatch.setenv("COLLECT_MASTER_KEYS", spec)
    assert backup.main(["backup", "rekey", str(tmp_path)]) == 1
    cap = capsys.readouterr()
    assert "אל תוציאו את המפתח הישן" in cap.err
    for name in ("gabi-20261102T000000Z.gbk", "gabi-20261103T000000Z.gbk", "gabi-20261104T000000Z.gbk"):
        assert name in cap.err
    assert "gabi-20261101T000000Z.gbk" not in cap.err          # הקובץ שסובב לא ברשימת הכשלים
    assert REKEY_REASONS["unreadable"] in cap.err and REKEY_REASONS["undecryptable"] in cap.err
    assert "'failed': 3" in cap.out                              # שורת הסיכום ב-stdout לא השתנתה


def test_cli_rekey_clean_run_prints_no_list(svc, tmp_path, monkeypatch, capsys):
    k1, k2 = generate_key(), generate_key()
    svc.sync()
    create_backup(svc.db.conn, tmp_path / "gabi-20261101T000000Z.gbk", SecretBox.from_spec(f"k1:{k1}"))
    monkeypatch.setenv("COLLECT_MASTER_KEYS", f"k2:{k2},k1:{k1}")
    assert backup.main(["backup", "rekey", str(tmp_path)]) == 0
    assert capsys.readouterr().err == ""


def test_lines_strip_control_characters_from_file_name():
    lines = rekey_failure_lines([("gabi-\n\x1b[31mALERT.gbk", "unreadable")])
    assert len(lines) == 1 and "\n" not in lines[0] and "\x1b" not in lines[0]
    assert "gabi-??[31mALERT.gbk" in lines[0]


def test_lines_capped_with_remainder_count():
    fails = [(f"gabi-{i:04d}.gbk", "undecryptable") for i in range(REKEY_LIST_MAX + 7)]
    lines = rekey_failure_lines(fails)
    assert len(lines) == REKEY_LIST_MAX + 1
    assert "ועוד 7" in lines[-1]
    assert rekey_failure_lines([]) == []


def test_lines_never_contain_key_material_or_exception_text(svc, tmp_path, monkeypatch):
    """הסיבה היא קטגוריה קבועה — לא טקסט החריגה (שעלול לכלול נתיב מלא / מזהה מפתח)."""
    spec = _mixed_dir(svc, tmp_path, monkeypatch)
    failures: list[tuple[str, str]] = []
    reencrypt_backups(tmp_path, SecretBox.from_spec(spec), failures)
    text = "\n".join(rekey_failure_lines(failures))
    assert str(tmp_path) not in text and "Permission denied" not in text
    for part in spec.replace(",", ":").split(":"):
        assert len(part) < 20 or part not in text


# ── python -m app.secret_rotation --backups ─────────────────────────────────────────────────────────────


def _rotation_env(monkeypatch, tmp_path, spec):
    from app import config
    monkeypatch.setenv("COLLECT_MASTER_KEYS", spec)
    monkeypatch.setattr(config, "load_settings", lambda *a, **k: SimpleNamespace(db_path=str(tmp_path / "g.db")))


def test_rotation_cli_unreadable_directory_exits_with_message_not_traceback(tmp_path, monkeypatch, capsys):
    _rotation_env(monkeypatch, tmp_path, f"k2:{generate_key()}")
    bdir = tmp_path / "bk"
    bdir.mkdir()

    def listdir(_d):
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr(backup.os, "listdir", listdir)
    with pytest.raises(SystemExit) as ei:
        secret_rotation.main(["--backups", str(bdir)])
    msg = str(ei.value.code)
    assert "לא ניתנת לקריאה" in msg and "כבר סובבו" in msg and "אל תוציאו את המפתח" in msg
    assert "'business_secrets'" in capsys.readouterr().out      # מה שכן סובב ב-DB מודפס לפני היציאה


def test_rotation_cli_missing_directory_exits_with_message(tmp_path, monkeypatch):
    _rotation_env(monkeypatch, tmp_path, f"k2:{generate_key()}")
    with pytest.raises(SystemExit) as ei:
        secret_rotation.main(["--backups", str(tmp_path / "nope")])
    assert "לא קיימת" in str(ei.value.code) and ei.value.code != 0


def test_rotation_cli_bad_usage_rejected_before_db_is_touched(tmp_path, monkeypatch):
    _rotation_env(monkeypatch, tmp_path, f"k2:{generate_key()}")
    for bad in (["--backups"], ["--backup", "x"], ["--backups", "a", "b"], ["x"]):
        with pytest.raises(SystemExit, match="שימוש"):
            secret_rotation.main(bad)
    assert not (tmp_path / "g.db").exists()                     # ה-DB לא נפתח ולא נוצר


def test_rotation_cli_lists_failed_backups(svc, tmp_path, monkeypatch, capsys):
    bdir = tmp_path / "bk"
    bdir.mkdir()
    spec = _mixed_dir(svc, bdir, monkeypatch)
    _rotation_env(monkeypatch, tmp_path, spec)
    with pytest.raises(SystemExit, match="אל תוציאו את המפתח הישן"):
        secret_rotation.main(["--backups", str(bdir)])
    cap = capsys.readouterr()
    assert "gabi-20261102T000000Z.gbk" in cap.err and "gabi-20261103T000000Z.gbk" in cap.err
    assert "'backups': 1" in cap.out and "'failed': 3" in cap.out


def test_rotation_cli_clean_run_exits_normally(svc, tmp_path, monkeypatch, capsys):
    k1, k2 = generate_key(), generate_key()
    svc.sync()
    bdir = tmp_path / "bk"
    bdir.mkdir()
    create_backup(svc.db.conn, bdir / "gabi-20261101T000000Z.gbk", SecretBox.from_spec(f"k1:{k1}"))
    _rotation_env(monkeypatch, tmp_path, f"k2:{k2},k1:{k1}")
    secret_rotation.main(["--backups", str(bdir)])
    cap = capsys.readouterr()
    assert "'backups': 1" in cap.out and "'failed': 0" in cap.out and cap.err == ""
    secret_rotation.main([])                                    # בלי --backups: כמו קודם
    assert "'backups'" not in capsys.readouterr().out


def test_source_guard():
    """הגנת-מקור: כל ספירת failed עוברת דרך fail() (שממלא גם את הרשימה), וה-CLI בודק ארגומנטים לפני ה-DB."""
    src = inspect.getsource(reencrypt_backups)
    assert src.count('out["failed"] += 1') == 1
    assert src.count("fail(p, ") == 5
    main = inspect.getsource(secret_rotation.main)
    assert main.index("שימוש:") < main.index("rotate_secretbox_tokens(")
    assert "except SecretError" in main and "rekey_failure_lines" in main


def test_integrity_failure_of_new_copy_reported_as_verify_failed(svc, tmp_path, monkeypatch):
    from app.secretbox import SecretError
    k1, k2 = generate_key(), generate_key()
    svc.sync()
    p = create_backup(svc.db.conn, tmp_path / "gabi-20261101T000000Z.gbk", SecretBox.from_spec(f"k1:{k1}"))
    before = p.read_bytes()

    def verify(_p, _box):
        raise SecretError("integrity_check נכשל")

    monkeypatch.setattr(backup, "verify_backup", verify)
    failures: list[tuple[str, str]] = []
    res = reencrypt_backups(tmp_path, SecretBox.from_spec(f"k2:{k2},k1:{k1}"), failures)
    assert res == {"rotated": 0, "current": 0, "failed": 1}
    assert failures == [(p.name, "verify_failed")]
    assert p.read_bytes() == before and [x.name for x in tmp_path.iterdir()] == [p.name]
