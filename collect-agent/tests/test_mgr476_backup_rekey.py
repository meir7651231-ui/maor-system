"""מנהל 476 (מבקר 296🟡): סיבוב מפתח שדלף מגיע גם לגיבויים.

לפני: `rotate_secretbox_tokens` עבר רק על business_secrets/TOTP; הגיבויים (GBK1, 30 יום) נשארו במפתח הישן ⇒
אחרי הוצאת k1 אף גיבוי לא נפתח. עכשיו: `reencrypt_backups(dir, box)` (וב-CLI: `python -m app.backup rekey <dir>`,
`python -m app.secret_rotation --backups <dir>`) — מצפין מחדש כל GBK1 למפתח הפעיל, בהחלפה אטומית אחרי
integrity_check, באותו שם (סבב 30 היום לא זז). אידמפוטנטי; קובץ שלא מפוענח לא נוגעים בו ונספר failed."""
from __future__ import annotations

import os
import stat

import pytest

from app import backup
from app.backup import create_backup, reencrypt_backups, rotate_backups, verify_backup
from app.secretbox import SecretBox, SecretError, generate_key


@pytest.fixture
def keys():
    return generate_key(), generate_key()


def _mk(svc, d, name, box):
    svc.sync()
    return create_backup(svc.db.conn, d / name, box)


def test_rekey_then_drop_old_key_backups_still_restore(svc, tmp_path, keys):
    k1, k2 = keys
    old = SecretBox.from_spec(f"k1:{k1}")
    a = _mk(svc, tmp_path, "gabi-20261101T000000Z.gbk", old)
    b = _mk(svc, tmp_path, "gabi-20261102T000000Z.gbk", old)
    counts = verify_backup(a, old)
    both = SecretBox.from_spec(f"k2:{k2},k1:{k1}")
    assert reencrypt_backups(tmp_path, both) == {"rotated": 2, "current": 0, "failed": 0}
    only_new = SecretBox.from_spec(f"k2:{k2}")
    assert verify_backup(a, only_new) == counts   # אותו תוכן, מפתח חדש
    assert verify_backup(b, only_new)
    with pytest.raises(SecretError):
        verify_backup(a, old)   # המפתח שדלף כבר לא פותח את העותק שבשרת
    for p in (a, b):
        assert stat.S_IMODE(p.stat().st_mode) == 0o600
    assert not list(tmp_path.glob(".*rekey"))   # לא נשארים קבצים זמניים


def test_restore_after_rekey_with_new_key_only(svc, tmp_path, keys):
    k1, k2 = keys
    a = _mk(svc, tmp_path, "gabi-20261101T000000Z.gbk", SecretBox.from_spec(f"k1:{k1}"))
    reencrypt_backups(tmp_path, SecretBox.from_spec(f"k2:{k2},k1:{k1}"))
    out = backup.restore_backup(a, tmp_path / "restored.sqlite3", SecretBox.from_spec(f"k2:{k2}"), env={})
    assert out.exists()


def test_idempotent_and_current_counted(svc, tmp_path, keys):
    k1, k2 = keys
    both = SecretBox.from_spec(f"k2:{k2},k1:{k1}")
    _mk(svc, tmp_path, "gabi-20261101T000000Z.gbk", SecretBox.from_spec(f"k1:{k1}"))
    _mk(svc, tmp_path, "gabi-20261102T000000Z.gbk", both)   # כבר במפתח החדש
    assert reencrypt_backups(tmp_path, both) == {"rotated": 1, "current": 1, "failed": 0}
    assert reencrypt_backups(tmp_path, both) == {"rotated": 0, "current": 2, "failed": 0}


def test_undecryptable_left_untouched_and_counted(svc, tmp_path, keys):
    k1, k2 = keys
    k0 = generate_key()
    lost = _mk(svc, tmp_path, "gabi-20261101T000000Z.gbk", SecretBox.from_spec(f"k0:{k0}"))
    before = lost.read_bytes()
    ok = _mk(svc, tmp_path, "gabi-20261102T000000Z.gbk", SecretBox.from_spec(f"k1:{k1}"))
    res = reencrypt_backups(tmp_path, SecretBox.from_spec(f"k2:{k2},k1:{k1}"))
    assert res == {"rotated": 1, "current": 0, "failed": 1}
    assert lost.read_bytes() == before   # לא נמחק, לא נדרס
    assert verify_backup(ok, SecretBox.from_spec(f"k2:{k2}"))


def test_non_gbk_files_and_symlinks_skipped(svc, tmp_path, keys):
    k1, k2 = keys
    (tmp_path / "notes.gbk").write_text("hello", encoding="ascii")
    other = tmp_path.parent / f"{tmp_path.name}-other"
    other.mkdir()
    real = _mk(svc, other, "real.gbk", SecretBox.from_spec(f"k1:{k1}"))
    os.symlink(real, tmp_path / "link.gbk")
    res = reencrypt_backups(tmp_path, SecretBox.from_spec(f"k2:{k2},k1:{k1}"))
    assert res == {"rotated": 0, "current": 0, "failed": 0}
    assert (tmp_path / "notes.gbk").read_text(encoding="ascii") == "hello"
    assert verify_backup(real, SecretBox.from_spec(f"k1:{k1}"))   # היעד של הקישור לא נגע


def test_name_and_mtime_kept_so_30_day_rotation_unchanged(svc, tmp_path, keys):
    k1, k2 = keys
    a = _mk(svc, tmp_path, "gabi-20261101T000000Z.gbk", SecretBox.from_spec(f"k1:{k1}"))
    os.utime(a, (1_700_000_000, 1_700_000_000))
    reencrypt_backups(tmp_path, SecretBox.from_spec(f"k2:{k2},k1:{k1}"))
    assert a.exists() and int(a.stat().st_mtime) == 1_700_000_000
    _mk(svc, tmp_path, "gabi-20261102T000000Z.gbk", SecretBox.from_spec(f"k2:{k2}"))
    assert rotate_backups(tmp_path, keep=1, max_age_days=None) == [a]


def test_missing_dir_fails_closed(tmp_path, keys):
    with pytest.raises(SecretError):
        reencrypt_backups(tmp_path / "nope", SecretBox.from_spec(f"k2:{keys[1]}"))


def test_cli_rekey_exit_codes(svc, tmp_path, keys, monkeypatch):
    k1, k2 = keys
    _mk(svc, tmp_path, "gabi-20261101T000000Z.gbk", SecretBox.from_spec(f"k1:{k1}"))
    monkeypatch.setenv("COLLECT_MASTER_KEYS", f"k2:{k2},k1:{k1}")
    assert backup.main(["x", "rekey", str(tmp_path)]) == 0
    monkeypatch.setenv("COLLECT_MASTER_KEYS", f"k3:{generate_key()}")
    _mk(svc, tmp_path, "gabi-20261103T000000Z.gbk", SecretBox.from_spec(f"k9:{generate_key()}"))
    assert backup.main(["x", "rekey", str(tmp_path)]) == 1   # יש failed ⇒ אסור להוציא מפתח
