"""מנהל 575 · סגירת GGGG (מבקר 369): שער ה-push של גבי בודק את ה-commit שנדחף, לא את עץ העבודה.

הבאג: ruff/pytest רצו ב-`$REPO/collect-agent` ⇒ קומיט עם E501 + תיקון בעץ בלי קומיט ⇒ השער ירוק וה-E501 יצא לענף.
התיקון: HEAD==הנדחף ו-collect-agent/ נקי ⇒ במקום (מהיר); אחרת ⇒ worktree זמני מנותק על ה-commit הנדחף, נמחק בסוף.
"""
from __future__ import annotations

import subprocess  # noqa: S404

from tests.test_critic_round369_gate_tree import _ruff_on_content
from tests.test_mgr573_prepush_gabi_gate import HOOK, _commit, _git, repo  # noqa: F401


def _push_sha(r, bindir, sha, base):
    import os
    env = {**os.environ, "PATH": f"{bindir}:{os.environ['PATH']}", "MAOR_SKIP_BUILD": "1",
           "GABI_PYTHON_BIN": str(bindir / "fakepy")}
    env.pop("GABI_SKIP_PYGATE", None)
    line = f"refs/heads/x {sha} refs/heads/collect-agent {base}\n"
    return subprocess.run(["bash", str(HOOK)], cwd=r, input=line, env=env,  # noqa: S603, S607
                          capture_output=True, text=True, check=False)


def _worktrees(r):
    return [ln for ln in _git(r, "worktree", "list", "--porcelain").splitlines() if ln.startswith("worktree ")]


def test_uncommitted_fix_does_not_hide_red_commit(repo):  # noqa: F811
    r, b = repo
    base = _git(r, "rev-parse", "HEAD")
    _commit(r, "collect-agent/a.py", "BAD = 1\n")
    (r / "collect-agent" / "a.py").write_text("X = 1\n", encoding="utf-8")
    _ruff_on_content(b)
    res = _push_sha(r, b, _git(r, "rev-parse", "HEAD"), base)
    assert res.returncode == 1, res.stdout + res.stderr
    assert "worktree זמני" in res.stdout
    assert len(_worktrees(r)) == 1  # ה-worktree הזמני נוקה
    assert (r / "collect-agent" / "a.py").read_text(encoding="utf-8") == "X = 1\n"  # עץ העבודה לא נגעו בו


def test_pushing_other_branch_checks_that_branch(repo):  # noqa: F811
    # git push origin side:collect-agent כשה-HEAD נקי וירוק ⇒ נבדק side (האדום)
    r, b = repo
    base = _git(r, "rev-parse", "HEAD")
    _git(r, "checkout", "-q", "-b", "side")
    _commit(r, "collect-agent/a.py", "BAD = 1\n")
    side = _git(r, "rev-parse", "HEAD")
    _git(r, "checkout", "-q", "-")
    _ruff_on_content(b)
    assert _push_sha(r, b, side, base).returncode == 1
    assert len(_worktrees(r)) == 1


def test_clean_head_runs_in_place(repo):  # noqa: F811
    r, b = repo
    base = _git(r, "rev-parse", "HEAD")
    _commit(r, "collect-agent/a.py", "X = 9\n")
    _ruff_on_content(b)
    res = _push_sha(r, b, _git(r, "rev-parse", "HEAD"), base)
    assert res.returncode == 0, res.stderr
    assert "worktree זמני" not in res.stdout  # המקרה הנפוץ — מהיר, בלי חילוץ


def test_red_worktree_but_green_commit_passes(repo):  # noqa: F811
    # הכיוון ההפוך: שינוי לא-מקומט אדום לא חוסם commit ירוק
    r, b = repo
    base = _git(r, "rev-parse", "HEAD")
    _commit(r, "collect-agent/a.py", "X = 8\n")
    (r / "collect-agent" / "a.py").write_text("BAD = 1\n", encoding="utf-8")
    _ruff_on_content(b)
    assert _push_sha(r, b, _git(r, "rev-parse", "HEAD"), base).returncode == 0
