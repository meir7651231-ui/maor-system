"""מבקר 491 · AAAAAAAAAA: סיבוב מפתח על תיקיית הגיבויים מדלג בשקט על גיבוי שלא נקרא ומדווח «אפס כשלים».

`backup.reencrypt_backups` קורא כל קובץ `*.gbk`; OSError (הרשאות — למשל הרצה כמשתמש אחר מזה שיצר את
הגיבויים ב-0600) ⇒ `continue` **בלי** `failed += 1`. התוצאה {"rotated": 0, "current": 0, "failed": 0}, ו-CLI של
`python -m app.secret_rotation --backups` מדפיס שהכול תקין ולא מזהיר «אל תוציאו את המפתח הישן» ⇒ המפעיל מוציא
את המפתח שדלף ⇒ כל הגיבויים שלא נקראו נשארו במפתח הישן ואינם ניתנים לשחזור. מצופה: קובץ גיבוי שלא נקרא נספר
ב-`failed` (כמו קובץ שלא מפוענח).

מנהל 747: תוקן — ה-xfail הוסר, ונוספו מקרים: הגיבויים האחרים עדיין מסובבים, הקובץ שלא נקרא לא נגעו בו,
גיבוי GBK1 עם בייטים פגומים נספר failed (קובץ זר לא-ASCII עדיין מדולג), תיקייה שלא נקראת ⇒ SecretError,
וה-CLI `python -m app.backup rekey` יוצא 1 עם אזהרה.
"""
from __future__ import annotations

import os
from pathlib import Path

import pytest

from app import backup
from app.backup import MAGIC, create_backup, reencrypt_backups, verify_backup
from app.secretbox import SecretBox, SecretError, generate_key


def _deny(monkeypatch, bad):
    real = Path.read_text

    def read_text(self, *a, **kw):
        if self == bad:
            raise PermissionError(13, "Permission denied", str(self))   # קובץ 0600 של משתמש אחר
        return real(self, *a, **kw)

    monkeypatch.setattr(Path, "read_text", read_text)


def test_unreadable_backup_counts_as_failed(svc, tmp_path, monkeypatch):
    k1, k2 = generate_key(), generate_key()
    svc.sync()
    bad = create_backup(svc.db.conn, tmp_path / "gabi-20261101T000000Z.gbk", SecretBox.from_spec(f"k1:{k1}"))
    _deny(monkeypatch, bad)
    res = reencrypt_backups(tmp_path, SecretBox.from_spec(f"k2:{k2},k1:{k1}"))
    assert res["failed"] == 1, res


def test_other_backups_still_rotated_and_unreadable_untouched(svc, tmp_path, monkeypatch):
    k1, k2 = generate_key(), generate_key()
    svc.sync()
    old = SecretBox.from_spec(f"k1:{k1}")
    bad = create_backup(svc.db.conn, tmp_path / "gabi-20261101T000000Z.gbk", old)
    good = create_backup(svc.db.conn, tmp_path / "gabi-20261102T000000Z.gbk", old)
    cur = create_backup(svc.db.conn, tmp_path / "gabi-20261103T000000Z.gbk", SecretBox.from_spec(f"k2:{k2}"))
    before = bad.read_bytes()
    _deny(monkeypatch, bad)
    res = reencrypt_backups(tmp_path, SecretBox.from_spec(f"k2:{k2},k1:{k1}"))
    assert res == {"rotated": 1, "current": 1, "failed": 1}
    monkeypatch.undo()
    assert bad.read_bytes() == before                                  # לא נדרס, לא נמחק
    assert not list(tmp_path.glob(".*.rekey"))                          # בלי קובץ זמני יתום
    assert verify_backup(good, SecretBox.from_spec(f"k2:{k2}"))
    assert verify_backup(cur, SecretBox.from_spec(f"k2:{k2}"))


@pytest.mark.skipif(os.name != "posix" or os.geteuid() == 0, reason="root קורא גם קובץ 0000")
def test_real_chmod_000_counts_as_failed(svc, tmp_path):
    k1, k2 = generate_key(), generate_key()
    svc.sync()
    bad = create_backup(svc.db.conn, tmp_path / "gabi-20261101T000000Z.gbk", SecretBox.from_spec(f"k1:{k1}"))
    os.chmod(bad, 0)
    try:
        res = reencrypt_backups(tmp_path, SecretBox.from_spec(f"k2:{k2},k1:{k1}"))
    finally:
        os.chmod(bad, 0o600)
    assert res == {"rotated": 0, "current": 0, "failed": 1}


def test_corrupt_gbk_with_non_ascii_bytes_counts_as_failed(tmp_path):
    (tmp_path / "gabi-20261101T000000Z.gbk").write_bytes(MAGIC.encode("ascii") + b"\xff\xfe\x00garbage")
    res = reencrypt_backups(tmp_path, SecretBox.from_spec(f"k2:{generate_key()}"))
    assert res == {"rotated": 0, "current": 0, "failed": 1}


def test_foreign_non_ascii_file_still_skipped(tmp_path):
    (tmp_path / "notes.gbk").write_bytes("שלום, זה לא גיבוי".encode())
    (tmp_path / "bin.gbk").write_bytes(b"\xff\xfe\x00\x01")
    (tmp_path / "empty.gbk").write_bytes(b"")
    res = reencrypt_backups(tmp_path, SecretBox.from_spec(f"k2:{generate_key()}"))
    assert res == {"rotated": 0, "current": 0, "failed": 0}


def test_unreadable_directory_fails_closed(tmp_path, monkeypatch):
    def listdir(_d):
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr(backup.os, "listdir", listdir)
    with pytest.raises(SecretError, match="לא ניתנת לקריאה"):
        reencrypt_backups(tmp_path, SecretBox.from_spec(f"k2:{generate_key()}"))


def test_subdirectory_named_gbk_skipped(tmp_path):
    (tmp_path / "old.gbk").mkdir()
    res = reencrypt_backups(tmp_path, SecretBox.from_spec(f"k2:{generate_key()}"))
    assert res == {"rotated": 0, "current": 0, "failed": 0}


def test_cli_rekey_exits_1_and_warns_on_unreadable(svc, tmp_path, monkeypatch, capsys):
    k1, k2 = generate_key(), generate_key()
    svc.sync()
    bad = create_backup(svc.db.conn, tmp_path / "gabi-20261101T000000Z.gbk", SecretBox.from_spec(f"k1:{k1}"))
    _deny(monkeypatch, bad)
    monkeypatch.setenv("COLLECT_MASTER_KEYS", f"k2:{k2},k1:{k1}")
    assert backup.main(["backup", "rekey", str(tmp_path)]) == 1
    err = capsys.readouterr().err
    assert "אל תוציאו את המפתח הישן" in err and "לא נקראו" in err
