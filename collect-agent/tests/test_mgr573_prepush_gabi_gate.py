"""מנהל 573 · סגירת FFFF (מבקר 368): שער push מקומי ל-Python של גבי.

הבאג: 13c293ad (מנהל 570) נדחף עם E501 — ה-hooks המקומיים הריצו רק את השערים של מאור (npm),
הענף collect-agent לא מוגן, וה-CI האדום הגיע אחרי הדחיפה. התיקון: `.githooks/pre-push` מריץ
`ruff check .` + `pytest -q -x` בתוך collect-agent כשהטווח הנדחף נוגע ב-`collect-agent/`.
הבדיקות כאן מריצות את ה-hook האמיתי בריפו git זמני, עם ruff/python מזויפים ב-PATH.
"""
from __future__ import annotations

import os
import shutil
import subprocess  # noqa: S404
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
HOOK = ROOT / ".githooks" / "pre-push"
ZEROS = "0" * 40
LONG_MSG = "בדיקה · קומיט עם הודעה ארוכה מספיק לשער"


def _git(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()  # noqa: S603, S607


@pytest.fixture
def repo(tmp_path):
    if not HOOK.exists() or shutil.which("git") is None or shutil.which("bash") is None:
        pytest.skip("אין hook/git/bash בעץ הזה")
    r = tmp_path / "repo"
    r.mkdir()
    _git(r, "init", "-q")
    _git(r, "config", "user.email", "t@example.invalid")
    _git(r, "config", "user.name", "t")
    (r / "README.md").write_text("x\n", encoding="utf-8")
    (r / "collect-agent").mkdir()
    (r / "collect-agent" / "a.py").write_text("X = 1\n", encoding="utf-8")
    _git(r, "add", "-A")
    _git(r, "commit", "-q", "-m", LONG_MSG)
    bindir = tmp_path / "bin"
    bindir.mkdir()
    return r, bindir


def _fake(bindir, name, code, log):
    p = bindir / name
    p.write_text(f'#!/bin/bash\necho "{name} $*" >> "{log}"\nexit {code}\n', encoding="utf-8")
    p.chmod(0o755)


def _push(r, bindir, base, *, env_extra=None):
    head = _git(r, "rev-parse", "HEAD")
    env = {**os.environ, "PATH": f"{bindir}:{os.environ['PATH']}", "MAOR_SKIP_BUILD": "1",
           "GABI_PYTHON_BIN": str(bindir / "fakepy")}
    env.pop("GABI_SKIP_PYGATE", None)
    env.update(env_extra or {})
    line = f"refs/heads/x {head} refs/heads/x {base}\n"
    return subprocess.run(["bash", str(HOOK)], cwd=r, input=line, env=env,  # noqa: S603, S607
                          capture_output=True, text=True, check=False)


def _commit(r, rel, text):
    p = r / rel
    p.write_text(text, encoding="utf-8")
    _git(r, "add", "-A")
    _git(r, "commit", "-q", "-m", LONG_MSG)


def test_ruff_red_blocks_push_touching_collect_agent(repo, tmp_path):
    r, b = repo
    log = tmp_path / "calls.log"
    base = _git(r, "rev-parse", "HEAD")
    _commit(r, "collect-agent/a.py", "X = 2\n")
    _fake(b, "ruff", 1, log)
    _fake(b, "fakepy", 0, log)
    res = _push(r, b, base)
    assert res.returncode == 1, res.stderr
    assert "ruff" in res.stderr
    assert "-m pytest" not in log.read_text(encoding="utf-8")  # ruff אדום ⇒ לא מגיעים ל-pytest


def test_pytest_red_blocks_push(repo, tmp_path):
    r, b = repo
    log = tmp_path / "calls.log"
    base = _git(r, "rev-parse", "HEAD")
    _commit(r, "collect-agent/a.py", "X = 3\n")
    _fake(b, "ruff", 0, log)
    # python מזויף: עובר את בדיקת «import pytest», נכשל בהרצת pytest
    p = b / "fakepy"
    p.write_text(f'#!/bin/bash\necho "py $*" >> "{log}"\n[ "$1" = "-c" ] && exit 0\nexit 1\n', encoding="utf-8")
    p.chmod(0o755)
    res = _push(r, b, base)
    assert res.returncode == 1, res.stderr
    assert "pytest" in res.stderr
    assert "-m pytest" in log.read_text(encoding="utf-8")


def test_green_gate_passes(repo, tmp_path):
    r, b = repo
    log = tmp_path / "calls.log"
    base = _git(r, "rev-parse", "HEAD")
    _commit(r, "collect-agent/a.py", "X = 4\n")
    _fake(b, "ruff", 0, log)
    _fake(b, "fakepy", 0, log)
    res = _push(r, b, base)
    assert res.returncode == 0, res.stderr
    calls = log.read_text(encoding="utf-8")
    assert "ruff check ." in calls and "-m pytest -q -x" in calls


def test_push_outside_collect_agent_skips_gabi_gate(repo, tmp_path):
    r, b = repo
    log = tmp_path / "calls.log"
    base = _git(r, "rev-parse", "HEAD")
    _commit(r, "README.md", "y\n")
    _fake(b, "ruff", 1, log)  # היה חוסם אילו רץ
    _fake(b, "fakepy", 1, log)
    res = _push(r, b, base)
    assert res.returncode == 0, res.stderr
    assert not log.exists()


def test_new_branch_without_base_is_conservative(repo, tmp_path):
    r, b = repo
    log = tmp_path / "calls.log"
    _fake(b, "ruff", 1, log)
    _fake(b, "fakepy", 0, log)
    res = _push(r, b, ZEROS)  # ענף חדש, אין origin/main ⇒ אין בסיס ⇒ השער רץ
    assert res.returncode == 1, res.stderr


def test_emergency_bypass(repo, tmp_path):
    r, b = repo
    log = tmp_path / "calls.log"
    base = _git(r, "rev-parse", "HEAD")
    _commit(r, "collect-agent/a.py", "X = 5\n")
    _fake(b, "ruff", 1, log)
    _fake(b, "fakepy", 1, log)
    res = _push(r, b, base, env_extra={"GABI_SKIP_PYGATE": "1"})
    assert res.returncode == 0, res.stderr


def test_precommit_runs_ruff_on_staged_gabi_python():
    s = (ROOT / ".githooks" / "pre-commit").read_text(encoding="utf-8")
    assert "GABI_PY" in s and "ruff check" in s and "GABI_SKIP_PYGATE" in s


def test_prepush_clears_git_env_for_gabi_tools():
    # נמצא בדחיפה של 573 עצמה: מ-worktree ה-hook רץ עם GIT_DIR ⇒ tracked_sh() (git ls-files) נפל ב-pytest
    s = HOOK.read_text(encoding="utf-8")
    assert s.count("git rev-parse --local-env-vars") >= 2


# ═══ הכרעת Grok 15.12 (בקשת סשן ה-AI): דחיפה שנוגעת רק ב-collect-agent/team/ ⇒ בלי ruff/pytest ═══
def test_team_only_push_skips_pytest(repo, tmp_path):
    r, b = repo
    log = tmp_path / "calls.log"
    base = _git(r, "rev-parse", "HEAD")
    (r / "collect-agent" / "team").mkdir()
    _commit(r, "collect-agent/team/BACKLOG.md", "- [ ] x\n")
    _fake(b, "ruff", 1, log)   # היה חוסם אילו רץ
    _fake(b, "fakepy", 1, log)
    res = _push(r, b, base)
    assert res.returncode == 0, res.stderr
    assert not log.exists()
    assert "רק ב-collect-agent/team/" in res.stdout


def test_team_plus_code_still_runs_full_gate(repo, tmp_path):
    r, b = repo
    log = tmp_path / "calls.log"
    base = _git(r, "rev-parse", "HEAD")
    (r / "collect-agent" / "team").mkdir()
    (r / "collect-agent" / "team" / "BACKLOG.md").write_text("- [ ] x\n", encoding="utf-8")
    _commit(r, "collect-agent/a.py", "X = 5\n")
    _fake(b, "ruff", 0, log)
    _fake(b, "fakepy", 0, log)
    res = _push(r, b, base)
    assert res.returncode == 0, res.stderr
    assert "-m pytest -q -x" in log.read_text(encoding="utf-8")


def test_team_lookalike_path_is_not_skipped(repo, tmp_path):
    r, b = repo
    log = tmp_path / "calls.log"
    base = _git(r, "rev-parse", "HEAD")
    (r / "collect-agent" / "teams").mkdir()
    _commit(r, "collect-agent/teams/x.py", "Y = 1\n")
    _fake(b, "ruff", 1, log)
    _fake(b, "fakepy", 0, log)
    res = _push(r, b, base)
    assert res.returncode == 1, res.stderr   # «teams/» אינו team/ ⇒ השער רץ (ruff אדום חוסם)
