"""מבקר סבב 369: תקיפת מנהל 573 (FFFF — שער Python מקומי לגבי) + תחום חדש: STATUS / קומיטים מול ריצות ה-CI בפועל.

נבדק [מאומת]:
  ✓ 573 FFFF: worktree אמיתי, קומיט עם שורה של 136 תווים ב-collect-agent/app ⇒ `.githooks/pre-push` ⇒ «ruff אדום… לא
    דוחפים», rc=1. pre-commit מריץ ruff על קבצי ה-Python שב-staging.
    ℹ️ `--no-verify` / `GABI_SKIP_PYGATE=1` / `GABI_PYTEST_ARGS` (מצמצם את pytest בלי אזהרה) — עקיפה בשקט, והענף עדיין
    לא מוגן; ה-CI הוא קו ההגנה היחיד אחריהם.
  🟡 GGGG · .githooks/pre-push (שער גבי): ruff/pytest רצים על **עץ העבודה** (`cd "$REPO/collect-agent"`), לא על ה-commit
    שנדחף (`$local_sha`). הוכחה: אותו קומיט עם E501, ואז תיקון בעץ העבודה **בלי קומיט** ⇒ «All checks passed!», rc=0 —
    וה-E501 יוצא לענף. אותו דבר ב-`git push origin <ענף-אחר>:collect-agent` או כשיש שינויים לא-מקומטים שמתקנים טעות.
  🟡 IIII · tests/test_mgr409_plan_contact_card_after_plan.py → test_missed_plan_moves_invoice_and_drops_card
    (בדיקה לא יציבה, לא דליפה): `assert "דנה" not in mv and "050" not in mv` — mv = detail של csv_contact_changed,
    שכולל `old_code_sha` (64 תווי hex אקראיים) ⇒ «050» מופיע בו בכ-1.5% מהריצות. נכשל ב-CI ב-aabb1495 וב-019014f5
    («assert ('דנה' not in '{"invoice":...23df1f3572"}'») ופעם אחת מקומית בסבב 368. הבדיקה צריכה לבדוק את השדות, לא
    תת-מחרוזת בתוך hash.
  תחום STATUS מול CI: 44 ריצות «collect-agent tests» אדומות על collect-agent (3 העמודים האחרונים). 13c293ad = ruff
    (STATUS באותו קומיט: «pytest מלא 12,299 ✓»); aabb1495/019014f5 = IIII; b4ac974f = sqlcipher
    test_demo_interactive_sigterm_stops_servers «השרת לא עלה» (ℹ️ לא יציבה); השאר = web e2e (ui-messages — TTT,
    תוקן ב-557; staff-settings; «אולי שינוי שם?»). ℹ️ אין רישום ב-STATUS של ריצות CI אדומות — שורות «✓» מקומיות בלבד.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

from tests.test_mgr573_prepush_gabi_gate import _commit, _git, _push, repo  # noqa: F401

ROOT = Path(__file__).resolve().parents[2]


def _ruff_on_content(bindir):
    p = bindir / "ruff"
    p.write_text('#!/bin/bash\ngrep -q BAD a.py && exit 1\nexit 0\n', encoding="utf-8")
    p.chmod(0o755)
    py = bindir / "fakepy"
    py.write_text("#!/bin/bash\nexit 0\n", encoding="utf-8")
    py.chmod(0o755)


def test_573_committed_red_blocks(repo):  # noqa: F811
    r, b = repo
    base = _git(r, "rev-parse", "HEAD")
    _commit(r, "collect-agent/a.py", "BAD = 1\n")
    _ruff_on_content(b)
    assert _push(r, b, base).returncode == 1


@pytest.mark.xfail(strict=True, reason="GGGG: השער בודק את עץ העבודה, לא את ה-commit שנדחף")
def test_gate_checks_pushed_commit_not_worktree(repo):  # noqa: F811
    r, b = repo
    base = _git(r, "rev-parse", "HEAD")
    _commit(r, "collect-agent/a.py", "BAD = 1\n")
    (r / "collect-agent" / "a.py").write_text("X = 1\n", encoding="utf-8")  # תיקון בעץ בלבד, בלי קומיט
    _ruff_on_content(b)
    assert _push(r, b, base).returncode == 1


@pytest.mark.xfail(strict=True, reason="IIII: «050» נבדק כתת-מחרוזת בתוך sha אקראי ⇒ נכשל ~1.5%")
def test_mgr409_pii_check_not_substring_of_hash():
    src = (ROOT / "collect-agent" / "tests" / "test_mgr409_plan_contact_card_after_plan.py").read_text(encoding="utf-8")
    assert not re.search(r'"050" not in mv\b', src)
