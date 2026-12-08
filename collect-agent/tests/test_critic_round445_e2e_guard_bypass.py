"""מבקר סבב 445 · BBBBBBBB ✓ (מנהל 689: מגן-המקור דויק — `/regex/.exec(url)` לא נתפס) — תקיפת התיקון:
CCCCCCCC — המגן (`DIRECT_SPAWN` ב-`web/tests/e2e-procs.check.ts`) סורק שורה-שורה ומתיר כל מה שאינו spawn/fork/exec/
execSync: (1) `execFile` **אסינכרוני** (מפעיל שרת ברקע בלי spawnServer ⇒ תהליך יתום — רק execFileSync הוכרז מותר);
(2) ייבוא מפוצל על כמה שורות עם כינוי (`import {\\n  spawn as launch,\\n} from 'node:child_process'`) ואז `launch(...)`.
אין כרגע הפרה בריפו — זה חור במגן (לא רגרסיה של 689; גם המגן הישן החמיץ).
בעלים: גבייה עיצוב · `web/tests/e2e-procs.check.ts` → `DIRECT_SPAWN` (לסרוק את הקובץ כולו לייבוא מ-child_process
ולאסור כל שם מלבד execFileSync).
הבדיקה שולפת את ביטויי `String.raw` מהקובץ ומריצה אותם בפייתון (תחביר תואם).
"""
import re
from pathlib import Path

import pytest

SRC = (Path(__file__).resolve().parents[1] / "web" / "tests" / "e2e-procs.check.ts").read_text(encoding="utf-8")
BLOCK = SRC[SRC.index("const DIRECT_SPAWN"):SRC.index("].join('|')")]
GUARD = re.compile("|".join(re.findall(r"String\.raw`([^`]*)`", BLOCK)))


def _lines_caught(text: str) -> bool:
    return any(GUARD.search(line) for line in text.split("\n"))


def test_control_guard_extracted():
    assert GUARD.search("const srv = spawn('python3', []);")
    assert not GUARD.search("const m = RX.exec(text);")


@pytest.mark.xfail(strict=True, reason="CCCCCCCC: execFile אסינכרוני עוקף את מגן-המקור")
def test_async_execfile_caught():
    assert _lines_caught("import { execFile } from 'node:child_process';\n"
                         "const p = execFile('npx', ['vite', 'preview']);")


@pytest.mark.xfail(strict=True, reason="CCCCCCCC: ייבוא מפוצל עם כינוי עוקף את מגן-המקור")
def test_multiline_aliased_import_caught():
    assert _lines_caught("import {\n  spawn as launch,\n} from 'node:child_process';\n"
                         "const p = launch('npx', ['vite']);")
