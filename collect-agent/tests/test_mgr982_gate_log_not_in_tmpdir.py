"""מנהל 982 — CI אדום (71ccfa6c, 24.12): «שומר TMPDIR» נפל ב-test 3.11 / 3.13 ו-sqlcipher 3.11 / 3.13 על
`gabi-pytest-<sha>.log` שנשאר ב-TMPDIR.

הסיבה: שער ה-push שומר מ-24.12 את הלוג המלא של pytest כשהוא נכשל (ברירת מחדל: TMPDIR). בדיקות ישנות שמריצות את ה-hook
האמיתי עם pytest מזויף אדום (573 ואחרות) לא קבעו GABI_KEEP_LOG_DIR ⇒ הלוג נחת ב-TMPDIR של הריצה.
התיקון: fixture אוטומטי ב-conftest מפנה את GABI_KEEP_LOG_DIR ל-basetemp של pytest.
"""
from __future__ import annotations

import os
import tempfile

from tests.test_mgr573_prepush_gabi_gate import _commit, _fake, _git, _push, repo  # noqa: F401


def test_red_gate_in_tests_leaves_no_log_in_tmpdir(repo, tmp_path):  # noqa: F811
    r, b = repo
    log = tmp_path / "calls.log"
    base = _git(r, "rev-parse", "HEAD")
    _commit(r, "collect-agent/a.py", "X = 7\n")
    _fake(b, "ruff", 0, log)
    p = b / "fakepy"
    p.write_text('#!/bin/bash\n[ "$1" = "-c" ] && exit 0\necho "FAILED tests/test_a.py::test_one - boom"; exit 1\n',
                 encoding="utf-8")
    p.chmod(0o755)
    tmpdir = tmp_path / "tmpdir"
    tmpdir.mkdir()
    res = _push(r, b, base, env_extra={"TMPDIR": str(tmpdir)})   # בלי GABI_KEEP_LOG_DIR — כמו הבדיקות הישנות
    assert res.returncode == 1
    assert "FAILED tests/test_a.py::test_one" in res.stderr, res.stderr
    assert not list(tmpdir.rglob("gabi-pytest-*.log")), "הלוג של השער דלף ל-TMPDIR"
    keep = os.environ["GABI_KEEP_LOG_DIR"]
    assert f"לוג מלא: {keep}/gabi-pytest-" in res.stderr, res.stderr


def test_conftest_points_keep_dir_away_from_tmpdir():
    keep = os.environ.get("GABI_KEEP_LOG_DIR", "")
    assert keep and os.path.isdir(keep)
    assert os.path.realpath(keep) != os.path.realpath(tempfile.gettempdir())
