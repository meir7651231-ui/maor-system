"""מבקר סבב 578 · AAAAAAAAAAAAA 🟡 — DB_PATH בצורת URI (`file:…`) נוצר 0644 (קריא לכולם), לא 0600.

`app/db.DB.__init__` מגביל את קובץ ה-DB (שמות/טלפונים/סכומים) ל-0600 רק כש-`on_disk`, ו-`on_disk` מוגדר
`path != ":memory:" and not path.startswith("file:")`. אבל `dbcrypt.open_db` מקבל `file:` כ-URI (uri=True) ופותח
קובץ אמיתי בדיסק ⇒ SQLite יוצר אותו לפי ה-umask (0644 תחת 022). אותו תנאי גם מדלג על
`dbcrypt.assert_encrypted_file` אחרי היצירה כש-DB_ENCRYPTION=sqlcipher (אימות «הקובץ באמת מוצפן»).
ביקורת: נתיב רגיל ⇒ 0600 (בדיקת test_security/test_db_encryption).
הצעה: לחלץ את נתיב הקובץ מה-URI (או לדחות URI שאינו mode=memory) ולהחיל עליו את אותו 0600 + אימות-הצפנה.
"""
from __future__ import annotations

import os
import stat

import pytest

from app.db import DB


@pytest.fixture
def umask022():
    old = os.umask(0o022)
    try:
        yield
    finally:
        os.umask(old)


def test_control_plain_path_is_owner_only(tmp_path, umask022):
    p = tmp_path / "plain.db"
    DB(str(p)).conn.close()
    assert stat.S_IMODE(p.stat().st_mode) == 0o600


@pytest.mark.xfail(strict=True, reason="AAAAAAAAAAAAA: DB_PATH=file:... נוצר לפי umask (0644), לא 0600")
def test_file_uri_db_path_is_owner_only(tmp_path, umask022):
    p = tmp_path / "uri.db"
    DB("file:" + str(p)).conn.close()
    assert p.exists()   # קובץ אמיתי בדיסק, לא DB בזיכרון
    assert stat.S_IMODE(p.stat().st_mode) == 0o600, oct(stat.S_IMODE(p.stat().st_mode))
