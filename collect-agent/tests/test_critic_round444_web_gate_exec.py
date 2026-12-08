"""מבקר סבב 444 · BBBBBBBB — שער `npm test` של web אדום ב-origin: `web/tests/e2e-procs.check.ts` («מגן-מקור: כל spawn
ב-e2e/ עובר דרך spawnServer») נכשל על `web/e2e/ui-notices-lists.mjs:44` (f537c96a, גבי עיצוב 8.12) —
`/inbox\\/(\\d+)\\/done/.exec(url)` (RegExp.exec, לא child_process) תואם את `\\bexec\\(` של המגן. כל push שמריץ את
השער נחסם. בעלים: גבייה עיצוב · `web/e2e/ui-notices-lists.mjs` (`.match(...)` במקום `.exec`) או דיוק המגן.
הבדיקה משחזרת את ביטוי המגן בפייתון ומריצה אותו על כל `web/e2e/*.mjs`.
"""
import re
from pathlib import Path

E2E = Path(__file__).resolve().parents[1] / "web" / "e2e"
OLD_GUARD = re.compile(r"(^|[^\w.])spawn\(|\bfork\(|\bexec\(|trackProc\(|from 'node:child_process'.*\bspawn\b")
# מנהל 689 (תוקן): המגן דויק — קריאה חשופה / ייבוא מ-child_process בלבד; מתודת exec של ביטוי רגולרי אינה spawn.
# הביטוי כאן הוא המראה של DIRECT_SPAWN ב-web/tests/e2e-procs.check.ts.
GUARD = re.compile("|".join([
    r"(^|[^\w.])(spawn|fork|exec)\(",
    r"trackProc\(",
    r"""\{[^}]*\b(spawn|fork|exec|execSync)\b[^}]*\}\s*from\s*['"](node:)?child_process['"]""",
    r"""import\s+(\*\s+as\s+)?\w+\s+from\s*['"](node:)?child_process['"]""",
    r"""(require|import)\(\s*['"](node:)?child_process['"]""",
]))


def _hits(rx=GUARD):
    return [f"{p.name}:{i}" for p in sorted(E2E.glob("*.mjs")) if p.name != "lib.mjs"
            for i, line in enumerate(p.read_text(encoding="utf-8").split("\n"), 1) if rx.search(line)]


def test_e2e_source_guard_clean():
    assert _hits() == []


def test_guard_mirror_matches_web_check():
    src = (E2E.parent / "tests" / "e2e-procs.check.ts").read_text(encoding="utf-8")
    assert "(^|[^\\w.])(spawn|fork|exec)\\(" in src and "DIRECT_SPAWN.test(l)" in src


def _line(hit):
    name, no = hit.split(":")
    return (E2E / name).read_text(encoding="utf-8").split("\n")[int(no) - 1]


def test_control_old_guard_only_hit_regexp_exec():
    hits = _hits(OLD_GUARD)
    assert hits and all(".exec(" in _line(h) for h in hits)
