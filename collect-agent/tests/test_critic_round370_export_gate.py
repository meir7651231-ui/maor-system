"""מבקר סבב 370 (אבן דרך): תקיפת מנהל 575 (GGGG + IIII) + תחום חדש — שלמות הייצוא העסקי וייצוא הלקוח.

נבדק [מאומת]:
  ✓ 575 GGGG: worktree אמיתי — E501 מקומט + תיקון בעץ בלי קומיט ⇒ «🔎 בודק את <sha> ב-worktree זמני… ruff אדום», rc=1;
    `git push <sha אחר>:collect-agent` כש-HEAD נקי ⇒ rc=1; ה-worktree הזמני מוסר בסוף.
  🟡 JJJJ · .githooks/pre-push (לולאת ה-refs): GABI_SHA = ה-ref **האחרון** שנוגע ב-collect-agent/ ⇒ push עם שני refs
    (`git push origin bad:collect-agent good:claude/y`, או `--all`) בודק רק את good ⇒ rc=0 וה-E501 יוצא ל-collect-agent.
  ✓ 575 IIII: הבדיקה של 409 משווה ערכים בלי שדות *_sha ⇒ לא תלויה ב-hash; טלפון אמיתי בערך אחר עדיין נתפס.
  🟡 KKKK · app/service.py → business_export (_BUSINESS_EXPORT_TABLES) + customer_data_export: הטבלה `conversations` לא
    מיוצאת — ובה הבטחת התשלום של הלקוח (state=promised, pause_until=2026-11-21 אחרי «אשלם ב-20 לחודש») וההסדר שהוצע
    (offered_plan, 3×400 ₪). רשימת ההחרגות המתועדת (סודות/טוקנים, גיבובי הסרה/bounce, dedupe) לא כוללת אותה, וגם
    ייצוא הלקוח (זכות העיון) לא מציג אותה.
    ℹ️ email_bounces/email_policy_streak/email_bounce_review — גיבובים, מוחרגים כמתועד.
"""
from __future__ import annotations

import json

import pytest

from tests.test_critic_round369_gate_tree import _ruff_on_content
from tests.test_mgr573_prepush_gabi_gate import HOOK, LONG_MSG, _git, repo  # noqa: F401


def _sha_after(r, rel, text):
    (r / rel).write_text(text, encoding="utf-8")
    _git(r, "add", "-A")
    _git(r, "commit", "-q", "-m", LONG_MSG)
    return _git(r, "rev-parse", "HEAD")


def _hook(r, b, lines):
    import os
    import subprocess  # noqa: S404
    env = {**os.environ, "PATH": f"{b}:{os.environ['PATH']}", "MAOR_SKIP_BUILD": "1",
           "GABI_PYTHON_BIN": str(b / "fakepy")}
    env.pop("GABI_SKIP_PYGATE", None)
    return subprocess.run(["bash", str(HOOK)], cwd=r, input=lines, env=env,  # noqa: S603, S607
                          capture_output=True, text=True, check=False).returncode


def _two_refs(repo):  # noqa: F811
    r, b = repo
    base = _git(r, "rev-parse", "HEAD")
    bad = _sha_after(r, "collect-agent/a.py", "BAD = 1\n")
    _git(r, "checkout", "-q", "--detach", base)
    good = _sha_after(r, "collect-agent/b.py", "Y = 2\n")
    _ruff_on_content(b)
    return r, b, base, bad, good


def test_575_single_bad_ref_blocked(repo):  # noqa: F811
    r, b, base, bad, good = _two_refs(repo)
    assert _hook(r, b, f"refs/heads/x {bad} refs/heads/collect-agent {base}\n") == 1


@pytest.mark.xfail(strict=True, reason="JJJJ: רק ה-ref האחרון שנוגע ב-collect-agent נבדק")
def test_every_pushed_ref_checked(repo):  # noqa: F811
    r, b, base, bad, good = _two_refs(repo)
    lines = f"refs/heads/x {bad} refs/heads/collect-agent {base}\nrefs/heads/y {good} refs/heads/claude/y {base}\n"
    assert _hook(r, b, lines) == 1


def _promised(svc):
    svc.sync()
    rids = svc.plan()
    svc.approve(rids[0], confirm_open=True)
    svc.dispatch()
    svc.inbound("sms", "050-1234567", "אשלם ב-20 לחודש")
    return svc.db.one("SELECT state, pause_until FROM conversations")


def test_promise_recorded(svc, fake_gi):
    c = _promised(svc)
    assert c["state"] == "promised" and c["pause_until"]


@pytest.mark.xfail(strict=True, reason="KKKK: conversations (הבטחת תשלום/הסדר שהוצע) לא בייצוא העסקי")
def test_business_export_includes_promise(svc, fake_gi):
    _promised(svc)
    ex = svc.business_export()
    assert "conversations" in ex or "pause_until" in json.dumps(ex, ensure_ascii=False)
