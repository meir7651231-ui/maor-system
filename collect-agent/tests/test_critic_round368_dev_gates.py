"""מבקר סבב 368: אימות EEEE (ruff) + תקיפת מנהל 571 + תחום חדש — שערי הפיתוח עצמם (hooks מקומיים ו-CI).

נבדק [מאומת]:
  ✓ EEEE: `ruff check .` ירוק על הבסיס (aeadc28d).
  ✓ 571: הסדר שהושלם בגלל «שולם» ידני ⇒ unmark ⇒ ההסדר חוזר ל-approved וההשהיה plan_request חוזרת;
    לקוח עם חשבונית נוספת מחוץ להסדר (9002): בזמן ששוחררה ההשהיה נוצרה תזכורת ל-9002, אושרה — dispatch ריק
    (ההשהיה שחזרה חוסמת). ℹ️ התזכורת ל-9002 נשארת «approved» בתור עד שההסדר ייגמר — בלי כרטיס לבעל העסק.
  🟠 FFFF · .githooks/pre-commit + .githooks/pre-push (ו-collect-agent ענף לא מוגן): אין שום שער מקומי ל-Python של גבי —
    commit שנוגע ב-collect-agent/app/*.py מריץ `npm run verify:fast` (הסוויטה של מאור, לא קשורה) ו-placeholder_guard;
    push מריץ `npm run build` (מאור). ruff/pytest/bandit של גבי לא רצים לפני היציאה מהדלת, והענף collect-agent לא מוגן
    (protected=false) ⇒ ה-CI רץ **אחרי** הדחיפה ולא חוסם. הוכחה: 13c293ad (מנהל 570) נדחף עם E501 — ה-CI
    «test (3.11/3.13)» failure, והענף נשאר אדום עד aeadc28d; באותו קומיט STATUS כתב «pytest מלא ✓».
"""
from __future__ import annotations

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def _hook(name):
    p = ROOT / ".githooks" / name
    if not p.exists():
        pytest.skip("אין .githooks בעץ הזה")
    return p.read_text(encoding="utf-8")


def test_ruff_clean_on_base():
    import shutil
    import subprocess  # noqa: S404
    ruff = shutil.which("ruff")
    if ruff is None:
        pytest.skip("ruff לא מותקן")
    r = subprocess.run([ruff, "check", "."], cwd=ROOT / "collect-agent",  # noqa: S603
                       capture_output=True, text=True, check=False)
    assert r.returncode == 0, r.stdout[-500:]


def test_local_hooks_gate_collect_agent_python():
    # FFFF נסגר (מנהל 573): ruff ב-pre-commit (קבצי staging) + ruff+pytest ב-pre-push כשהדחיפה נוגעת ב-collect-agent/
    both = _hook("pre-commit") + _hook("pre-push")
    assert "collect-agent" in both and "ruff" in both and "pytest" in both
