"""מבקר סבב 313 (שומר · גבי בדיקות): כל JS מוטמע בדפי HTML של השרת עובר `node --check`.

רקע: 312🔴 — מירכאות חסרות ב-app/ui.html הרגו את /ui, ושום שער לא תפס (אין פרסור JS ב-pytest). מנהל 496 הפך את
בדיקת ui.html לשער קבוע. נבדק [מאומת] שיש עוד דף אחד עם JS מוטמע — `orbit_connect.CONNECT_PAGE` (/connect/orbit) — והוא
לא היה מכוסה. סריקה בדפדפן (390px, DEMO=1, pageerror/console/גלילה רוחבית) של 13 משטחים: /, /ui, /app/ (סקירה/תשובות/
הגדרות), /p/{code}, /p/{code}/done, /p/לא-קיים (404 נקי), /u/{token}, /u/לא-תקף (404 נקי), /connect/orbit (ריק +
טוקן פגום ⇒ 401 צפוי), /pay/{code} — 0 שגיאות JS, sw=390 בכולם. השומר הזה מכסה את שני הדפים.
"""
from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

import pytest

from app.orbit_connect import CONNECT_PAGE

ROOT = Path(__file__).resolve().parents[1]
_INLINE = re.compile(r"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>", re.S | re.I)
PAGES = {"ui.html": (ROOT / "app" / "ui.html").read_text(encoding="utf-8"),
         "connect": CONNECT_PAGE.replace("__NEXT__", "/app/#/dashboard")}


@pytest.mark.skipif(shutil.which("node") is None, reason="node לא מותקן")
@pytest.mark.parametrize("name", sorted(PAGES))
def test_inline_scripts_parse(name, tmp_path):
    scripts = _INLINE.findall(PAGES[name])
    assert scripts, f"{name}: לא נמצא סקריפט מוטמע"
    for i, s in enumerate(scripts):
        f = tmp_path / f"{name}.{i}.js"
        f.write_text(s, encoding="utf-8")
        r = subprocess.run(["node", "--check", str(f)], capture_output=True, text=True, timeout=60)  # noqa: S603, S607
        assert r.returncode == 0, f"{name}#{i}: {r.stderr[-300:]}"
