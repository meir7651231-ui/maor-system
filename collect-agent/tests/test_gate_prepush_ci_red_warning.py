"""BACKLOG מנהל 812 — «מי שדוחף בודק שהריצה הקודמת ירוקה» הפך מאוטומטי-ידני לאזהרה ב-`.githooks/pre-push`.

ה-CI של collect-agent היה אדום 33 שעות ו-34 דחיפות נכנסו מעליו. עכשיו: דחיפה ל-`refs/heads/collect-agent` ⇒ שאילתת
`gh api …/actions/runs?branch=collect-agent&per_page=1`; ריצה אחרונה אדומה ⇒ אזהרה עם הקישור. **לא חוסם** (הדחיפה
שמתקנת את ה-CI חייבת לעבור). אין gh / תשובה ריקה / ענף אחר ⇒ שקט. מריץ את ה-hook האמיתי בריפו זמני עם gh מזויף.
"""
from __future__ import annotations

import os
import subprocess  # noqa: S404

import pytest

from tests.test_mgr573_prepush_gabi_gate import HOOK, _commit, _git, repo  # noqa: F401


def _fake_gh(bindir, log, out):
    p = bindir / "gh"
    p.write_text(f'#!/bin/bash\necho "gh $*" >> "{log}"\nprintf \'%b\' "{out}"\n', encoding="utf-8")
    p.chmod(0o755)


def _push_to(r, bindir, remote_ref, *, gh=True, extra=None):
    base = _git(r, "rev-parse", "HEAD")
    _commit(r, "README.md", "y\n")            # מחוץ ל-collect-agent ⇒ שער ה-pytest לא רץ
    head = _git(r, "rev-parse", "HEAD")
    path = f"{bindir}:{os.environ['PATH']}" if gh else f"{bindir}:/usr/bin:/bin"
    env = {**os.environ, "PATH": path, "MAOR_SKIP_BUILD": "1", "GABI_CI_REPO": "o/r"}
    env.pop("GABI_SKIP_CI_CHECK", None)
    env.update(extra or {})
    line = f"refs/heads/x {head} {remote_ref} {base}\n"
    return subprocess.run(["bash", str(HOOK)], cwd=r, input=line, env=env,  # noqa: S603, S607
                          capture_output=True, text=True, check=False)


RED = "completed\\tfailure\\tabc123456\\thttps://github.com/o/r/actions/runs/1\\n"
GREEN = "completed\\tsuccess\\tabc123456\\thttps://github.com/o/r/actions/runs/2\\n"
RUNNING = "in_progress\\t\\tabc123456\\thttps://github.com/o/r/actions/runs/3\\n"


def test_red_ci_warns_but_does_not_block(repo, tmp_path):  # noqa: F811
    r, b = repo
    log = tmp_path / "gh.log"
    _fake_gh(b, log, RED)
    res = _push_to(r, b, "refs/heads/collect-agent")
    assert res.returncode == 0, res.stderr
    assert "ה-CI האחרון על collect-agent אדום" in res.stderr and "actions/runs/1" in res.stderr
    assert "repos/o/r/actions/runs?branch=collect-agent&per_page=1" in log.read_text(encoding="utf-8")


@pytest.mark.parametrize("out", [GREEN, RUNNING, ""])
def test_green_running_or_empty_is_silent(repo, tmp_path, out):  # noqa: F811
    r, b = repo
    _fake_gh(b, tmp_path / "gh.log", out)
    res = _push_to(r, b, "refs/heads/collect-agent")
    assert res.returncode == 0 and "אדום" not in res.stderr, res.stderr


def test_other_branch_does_not_query(repo, tmp_path):  # noqa: F811
    r, b = repo
    log = tmp_path / "gh.log"
    _fake_gh(b, log, RED)
    res = _push_to(r, b, "refs/heads/claude/x")
    assert res.returncode == 0 and "אדום" not in res.stderr
    assert not log.exists()


def test_skip_env_does_not_query(repo, tmp_path):  # noqa: F811
    r, b = repo
    log = tmp_path / "gh.log"
    _fake_gh(b, log, RED)
    res = _push_to(r, b, "refs/heads/collect-agent", extra={"GABI_SKIP_CI_CHECK": "1"})
    assert res.returncode == 0 and not log.exists()


def test_failing_gh_is_silent(repo, tmp_path):  # noqa: F811
    r, b = repo
    p = b / "gh"
    p.write_text("#!/bin/bash\necho boom >&2\nexit 1\n", encoding="utf-8")
    p.chmod(0o755)
    res = _push_to(r, b, "refs/heads/collect-agent")
    assert res.returncode == 0 and "אדום" not in res.stderr, res.stderr
