"""גבי מבקר סבב 375 · SSSS 🟠 — פצצת שעון בסבב הגיבויים.

`app/backup.py` → `snapshot_backup(now=...)` משתמש ב-``now`` רק לשם הקובץ, אבל קורא ל-
`rotate_backups(d, keep)` בלי ``now`` ⇒ מחיקת-הגיל (30 יום) נמדדת מול שעון-הקיר.
מ-3.12.2026 `tests/test_backup.py::test_snapshot_rotation_keeps_newest` (חותמות 1–5.11.2026)
נכשלת בכל הרצה: הגיבוי של 3.11 נמחק כ«ישן» ⇒ נשארים 2 במקום 3. השער (pre-push, pytest -x)
וה-CI אדומים לכל הצוות. כאן אותו תרחיש עם חותמות 2020 ⇒ דטרמיניסטי, לא תלוי בתאריך ההרצה.
"""
import pytest

from tests.test_backup import _box, _db  # noqa: F401


@pytest.mark.xfail(strict=True, reason="SSSS: snapshot_backup לא מעביר now ל-rotate_backups")
def test_snapshot_rotation_uses_injected_now(tmp_path):
    from app.backup import snapshot_backup
    db, box = _db(tmp_path), _box()
    d = tmp_path / "bk"
    for i in range(1, 6):
        snapshot_backup(db.conn, d, box, keep=3, now=f"2020010{i}T000000Z")
    names = sorted(p.name for p in d.iterdir())
    assert names == [f"gabi-2020010{i}T000000Z.gbk" for i in (3, 4, 5)]
