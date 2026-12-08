"""מבקר סבב 444 · BBBBBBBB — שער `npm test` של web אדום ב-origin: `web/tests/e2e-procs.check.ts` («מגן-מקור: כל spawn
ב-e2e/ עובר דרך spawnServer») נכשל על `web/e2e/ui-notices-lists.mjs:44` (f537c96a, גבי עיצוב 8.12) —
`/inbox\\/(\\d+)\\/done/.exec(url)` (RegExp.exec, לא child_process) תואם את `\\bexec\\(` של המגן. כל push שמריץ את
השער נחסם. בעלים: גבייה עיצוב · `web/e2e/ui-notices-lists.mjs` (`.match(...)` במקום `.exec`) או דיוק המגן.
הבדיקה משחזרת את ביטוי המגן בפייתון ומריצה אותו על כל `web/e2e/*.mjs`.
"""
import re
from pathlib import Path

import pytest

E2E = Path(__file__).resolve().parents[1] / "web" / "e2e"
GUARD = re.compile(r"(^|[^\w.])spawn\(|\bfork\(|\bexec\(|trackProc\(|from 'node:child_process'.*\bspawn\b")


def _hits():
    return [f"{p.name}:{i}" for p in sorted(E2E.glob("*.mjs")) if p.name != "lib.mjs"
            for i, line in enumerate(p.read_text(encoding="utf-8").split("\n"), 1) if GUARD.search(line)]


@pytest.mark.xfail(strict=True, reason="BBBBBBBB: ui-notices-lists.mjs מפיל את מגן-המקור של e2e (RegExp.exec)")
def test_e2e_source_guard_clean():
    assert _hits() == []


def test_control_only_regexp_exec_hits():
    assert all(h.startswith("ui-notices-lists.mjs:") for h in _hits())
