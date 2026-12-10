"""מבקר 491 · AAAAAAAAAA: סיבוב מפתח על תיקיית הגיבויים מדלג בשקט על גיבוי שלא נקרא ומדווח «אפס כשלים».

`backup.reencrypt_backups` קורא כל קובץ `*.gbk`; OSError (הרשאות — למשל הרצה כמשתמש אחר מזה שיצר את
הגיבויים ב-0600) ⇒ `continue` **בלי** `failed += 1`. התוצאה {"rotated": 0, "current": 0, "failed": 0}, ו-CLI של
`python -m app.secret_rotation --backups` מדפיס שהכול תקין ולא מזהיר «אל תוציאו את המפתח הישן» ⇒ המפעיל מוציא
את המפתח שדלף ⇒ כל הגיבויים שלא נקראו נשארו במפתח הישן ואינם ניתנים לשחזור. מצופה: קובץ גיבוי שלא נקרא נספר
ב-`failed` (כמו קובץ שלא מפוענח).
"""
from __future__ import annotations

from pathlib import Path

import pytest

from app.backup import create_backup, reencrypt_backups
from app.secretbox import SecretBox, generate_key


@pytest.mark.xfail(strict=True, reason="AAAAAAAAAA: גיבוי שלא נקרא לא נספר failed בסיבוב המפתח")
def test_unreadable_backup_counts_as_failed(svc, tmp_path, monkeypatch):
    k1, k2 = generate_key(), generate_key()
    svc.sync()
    bad = create_backup(svc.db.conn, tmp_path / "gabi-20261101T000000Z.gbk", SecretBox.from_spec(f"k1:{k1}"))
    real = Path.read_text

    def read_text(self, *a, **kw):
        if self == bad:
            raise PermissionError(13, "Permission denied", str(self))   # קובץ 0600 של משתמש אחר
        return real(self, *a, **kw)

    monkeypatch.setattr(Path, "read_text", read_text)
    res = reencrypt_backups(tmp_path, SecretBox.from_spec(f"k2:{k2},k1:{k1}"))
    assert res["failed"] == 1, res
