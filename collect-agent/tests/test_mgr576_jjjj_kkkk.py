"""מנהל 576 · סגירת JJJJ + KKKK (מבקר 370).

JJJJ: שער ה-push שמר רק את ה-ref **האחרון** שנוגע ב-collect-agent/ ⇒ `git push origin bad:collect-agent good:claude/y`
      בדק רק את good. עכשיו כל sha נוגע נבדק (בלי כפילות), וכל worktree זמני נוקה.
KKKK: הטבלה conversations (הבטחת תשלום + מועד, הסדר שהוצע) לא יוצאה בייצוא העסקי ולא בייצוא הלקוח (זכות העיון).
"""
from __future__ import annotations

import subprocess  # noqa: S404

from tests.test_critic_round369_gate_tree import _ruff_on_content
from tests.test_critic_round370_export_gate import _hook, _promised, _sha_after
from tests.test_mgr573_prepush_gabi_gate import HOOK, _git, repo  # noqa: F401


def _ln(name, sha, dst, base):
    return f"refs/heads/{name} {sha} refs/heads/{dst} {base}\n"


def _run(r, b, lines):
    import os
    env = {**os.environ, "PATH": f"{b}:{os.environ['PATH']}", "MAOR_SKIP_BUILD": "1",
           "GABI_PYTHON_BIN": str(b / "fakepy")}
    env.pop("GABI_SKIP_PYGATE", None)
    return subprocess.run(["bash", str(HOOK)], cwd=r, input=lines, env=env,  # noqa: S603, S607
                          capture_output=True, text=True, check=False)


def _two(repo):  # noqa: F811
    r, b = repo
    base = _git(r, "rev-parse", "HEAD")
    bad = _sha_after(r, "collect-agent/a.py", "BAD = 1\n")
    _git(r, "checkout", "-q", "--detach", base)
    good = _sha_after(r, "collect-agent/b.py", "Y = 2\n")
    _ruff_on_content(b)
    return r, b, base, bad, good


def test_bad_ref_first_or_last_blocks(repo):  # noqa: F811
    r, b, base, bad, good = _two(repo)
    a, g = _ln("x", bad, "collect-agent", base), _ln("y", good, "claude/y", base)
    for lines in (a + g, g + a):
        assert _hook(r, b, lines) == 1


def test_two_good_refs_pass_and_worktrees_cleaned(repo):  # noqa: F811
    r, b, base, bad, good = _two(repo)
    good2 = _sha_after(r, "collect-agent/c.py", "Z = 3\n")
    res = _run(r, b, _ln("y", good, "claude/y", base) + _ln("z", good2, "claude/z", base))
    assert res.returncode == 0, res.stdout + res.stderr
    assert res.stdout.count("🐍 שער push (גבי") == 2
    wts = [ln for ln in _git(r, "worktree", "list", "--porcelain").splitlines() if ln.startswith("worktree ")]
    assert len(wts) == 1


def test_same_sha_twice_checked_once(repo):  # noqa: F811
    r, b, base, bad, good = _two(repo)
    res = _run(r, b, _ln("y", good, "claude/y", base) + _ln("y", good, "claude/w", base))
    assert res.returncode == 0, res.stdout + res.stderr
    assert res.stdout.count("🐍 שער push (גבי") == 1


def test_business_export_has_promise_row(svc, fake_gi):
    _promised(svc)
    ex = svc.business_export()
    rows = ex["conversations"]
    assert len(rows) == 1 and rows[0]["state"] == "promised" and rows[0]["pause_until"]
    audit = svc.db.one("SELECT detail FROM audit WHERE action='business_export' ORDER BY id DESC LIMIT 1")
    assert '"conversations": 1' in audit["detail"]


def test_customer_export_has_conversation(svc, fake_gi):
    _promised(svc)
    cid = svc.db.one("SELECT customer_id FROM conversations")["customer_id"]
    conv = svc.customer_data_export(cid)["conversation"]
    assert conv["state"] == "promised" and conv["pause_until"]
    assert set(conv) == {"state", "offered_plan", "pause_until", "updated_at"}


def test_customer_without_conversation_is_none(svc, fake_gi):
    svc.sync()
    cid = svc.db.one("SELECT id FROM customers ORDER BY id")["id"]
    assert svc.customer_data_export(cid)["conversation"] is None
