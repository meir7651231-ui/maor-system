"""גבי בדיקות (12.12): שער ה-push בוחר python רק אם יש לו גם את תלויות הפרויקט, לא רק pytest.

מה קרה: בקונטיינר חדש ה-hook בחר את python3 של המערכת (יש לו pytest, אין httpx). conftest נפל על
«ModuleNotFoundError: No module named 'httpx'», וה-push נחסם עם «pytest של collect-agent נכשל». זה נראה כמו
בדיקה אדומה, אבל הבעיה הייתה בסביבה. עכשיו הבדיקה היא `import pytest, httpx, fastapi`. אם יש python עם pytest
בלבד, השער אומר במפורש שחסרות תלויות.
"""
from __future__ import annotations

import pytest

from tests.test_mgr573_prepush_gabi_gate import (
    _commit,
    _fake,
    _git,
    _push,
    repo,  # noqa: F401 — fixture (דרך gate, בלי צל של פרמטר)
)

__all__ = ["gate"]


@pytest.fixture
def gate(request):
    return request.getfixturevalue("repo")


def _py(bindir, name, log, *, has_deps):
    """python מזויף: `-c "import pytest"` מצליח תמיד, הבדיקה עם התלויות רק אם has_deps; ‏`-m pytest` ירוק."""
    p = bindir / name
    deps = "exit 0" if has_deps else "exit 1"
    p.write_text(
        f'#!/bin/bash\necho "{name} $*" >> "{log}"\n'
        f'if [ "$1" = "-c" ]; then case "$2" in *httpx*) {deps};; *) exit 0;; esac; fi\nexit 0\n',
        encoding="utf-8")
    p.chmod(0o755)


def _no_system_python(bindir, log):
    # אחרי GABI_PYTHON_BIN ה-hook מנסה python3 / python3.1x מה-PATH. ב-CI ל-python3 יש את כל התלויות ⇒ מסתירים
    for n in ("python3", "python3.13", "python3.12", "python3.11"):
        _fake(bindir, n, 1, log)


def test_pytest_only_python_is_rejected_with_a_clear_reason(gate, tmp_path):
    r, b = gate
    log = tmp_path / "calls.log"
    base = _git(r, "rev-parse", "HEAD")
    _commit(r, "collect-agent/a.py", "X = 5\n")
    _fake(b, "ruff", 0, log)
    _no_system_python(b, log)
    _py(b, "fakepy", log, has_deps=False)
    res = _push(r, b, base)
    assert res.returncode == 1, res.stderr
    assert "חסרות תלויות הפרויקט" in res.stderr and "fakepy" in res.stderr
    assert "pytest של collect-agent נכשל" not in res.stderr      # לא מתחזה לבדיקה אדומה
    assert "-m pytest" not in log.read_text(encoding="utf-8")


def test_python_with_deps_is_used(gate, tmp_path):
    r, b = gate
    log = tmp_path / "calls.log"
    base = _git(r, "rev-parse", "HEAD")
    _commit(r, "collect-agent/a.py", "X = 6\n")
    _fake(b, "ruff", 0, log)
    _no_system_python(b, log)
    _py(b, "fakepy", log, has_deps=True)
    res = _push(r, b, base)
    assert res.returncode == 0, res.stderr
    calls = log.read_text(encoding="utf-8")
    assert "fakepy -c import pytest, httpx, fastapi" in calls and "fakepy -m pytest" in calls
