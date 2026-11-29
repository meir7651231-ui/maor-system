"""מבקר סבב 312 · 🔴 (גבייה עיצוב · גבי בדיקות): /ui מת — שגיאת תחביר JS מ-מנהל 495.

`app/ui.html` (מנהל 495, `ab9a3f2e`): בהוספת `api_from_previous_source` למפת הסיבות, למחרוזת של `csv_not_in_source`
נמחק המירכאות הסוגרות («…עדיין פתוחה? אשרו מחדש,» בלי `"`) ⇒ כל הסקריפט של הדף נכשל בטעינה:
`pageerror: Invalid or unexpected token` [מאומת בדפדפן, DEMO=1]. הדף מוצג בלי נתונים — אין רשימת חובות, אין תור, אין
כפתורים. 9 מתוך 20 מסעות ה-e2e נכשלים (ui, ui-openlist, ui-messages, ui-dsr, ui-restore-hold, ui-plans-missed,
app-email-state, app-staff-owner-only, app-csv-fresh — גם בהרצה חוזרת, גם בלי עומס).
פער שער: pytest המלא + ruff עברו ב-495 — אין בדיקה שמפרסרת את ה-JS של /ui, ו-20 המסעות לא רצים לפני push.
הבדיקה: `node --check` על הסקריפט המוטמע.
"""
from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

import pytest

UI = Path(__file__).resolve().parents[1] / "app" / "ui.html"


def _script() -> str:
    m = re.search(r"<script>(.*?)</script>", UI.read_text(encoding="utf-8"), re.S)
    assert m
    return m.group(1)


def test_ui_has_inline_script_control():
    assert "api(" in _script()


@pytest.mark.skipif(shutil.which("node") is None, reason="node לא מותקן")
@pytest.mark.xfail(strict=True, reason="סבב 312 🔴: מנהל 495 שבר את תחביר ה-JS של /ui (מירכאות חסרות)")
def test_ui_script_parses(tmp_path):
    f = tmp_path / "ui.js"
    f.write_text(_script(), encoding="utf-8")
    r = subprocess.run(["node", "--check", str(f)], capture_output=True, text=True, timeout=60)  # noqa: S603, S607
    assert r.returncode == 0, r.stderr[-400:]
