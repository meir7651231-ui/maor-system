"""סריקת סודות בעץ הפרויקט — מקור יחיד (הפעלה 479).

לפני כן `test_no_secrets_committed` עבר ב-`rglob` על כל העץ כולל `web/node_modules`: כשרסיס אחר של pytest
(או `npm ci` במקביל) יצר/מחק קבצים שם, `read_text` נפל ב-FileNotFoundError ⇒ כשל אקראי שאינו סוד.
עכשיו: `os.walk` שגוזם תיקיות שאינן קוד-שלנו (node_modules/.venv/מטמונים) לפני הירידה אליהן,
וקובץ שנעלם בין הרשימה לקריאה מדולג (הוא לא בעץ ⇒ אין מה לדווח).
"""
from __future__ import annotations

import os
import re
from pathlib import Path

SKIP_DIRS = frozenset({".git", "__pycache__", ".pytest_cache", "collect_agent.egg-info", ".venv",
                       "node_modules", ".ruff_cache"})
SKIP_SUFFIXES = (".pyc", ".sqlite3")


def iter_scan_files(root: Path):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fn in filenames:
            p = Path(dirpath) / fn
            if p.suffix in SKIP_SUFFIXES or p.is_symlink():
                continue
            yield p


def scan_secrets(root: Path, patterns) -> list[str]:
    hits = []
    for p in iter_scan_files(root):
        try:
            txt = p.read_text(encoding="utf-8", errors="ignore")
        except (FileNotFoundError, NotADirectoryError, IsADirectoryError):
            continue  # נמחק/הוחלף תוך כדי סריקה — לא בעץ
        for pat, name in patterns:
            if re.search(pat, txt):
                hits.append(f"{p.relative_to(root).as_posix()}: {name}")
    return hits
