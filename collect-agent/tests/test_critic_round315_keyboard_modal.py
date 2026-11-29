"""מבקר סבב 315 (גבייה עיצוב): נגישות מקלדת בלבד במסע העסק החדש — מודאל «תצוגה ואישור».

נבדק [מאומת בדפדפן, /app/ 390px, REQUIRE_USER_LOGIN=1, עסק CSV חדש — Tab/Shift+Tab/Enter/Space/Escape בלבד]:
  ✓ אימות 314 V (מנהל 499): ₪+$ — «אפשר לשלם את 1,200 ₪ בקישור… על $300 נשלח לכם פרטי תשלום בנפרד» + פעולה לבעלים
    «לשלוח ללקוח פרטי תשלום ל-$300»; לקוח במטבע אחד — ללא שינוי.
  ✓ «תצוגה ואישור» מושג ב-Tab; Enter פותח; המיקוד נכנס למודאל (role=dialog, aria-modal); Tab עובר: סגירה ⇒ שלב ⇒ SMS ⇒
    מייל ⇒ טקסט ⇒ «הסכום עדיין פתוח» (Space מסמן) ⇒ «✓ אשר ושלח» (Enter ⇒ ביומן היוצאים); Escape סוגר.
  ✓ «שולם» בחשבוניות: Tab ⇒ Enter («לאשר: שולם?») ⇒ Enter ⇒ סומן.
  🟡 W · web/src/components/MessagePreview.tsx (~82–87): אין לכידת מיקוד — מ«ביטול» Tab אחד יוצא מהמודאל ל-BODY של
    הדף שמאחור (aria-modal מבטיח שזה לא יקרה); ואחרי Escape המיקוד נשאר על BODY ולא חוזר לכפתור «תצוגה ואישור» —
    משתמש/ת מקלדת או קורא מסך מתחיל/ה מראש הדף. צפוי: לכידת Tab/Shift+Tab בתוך הדיאלוג + החזרת מיקוד לכפתור הפותח.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

MP = Path(__file__).resolve().parents[1] / "web" / "src" / "components" / "MessagePreview.tsx"


def test_modal_is_aria_dialog_with_escape_control():
    src = MP.read_text(encoding="utf-8")
    assert 'role="dialog"' in src and 'aria-modal="true"' in src and "Escape" in src


@pytest.mark.xfail(strict=True, reason="סבב 315 W: מודאל «תצוגה ואישור» בלי לכידת מיקוד ובלי החזרת מיקוד")
def test_modal_traps_and_restores_focus():
    src = MP.read_text(encoding="utf-8")
    traps = re.search(r"key\s*===\s*['\"]Tab['\"]", src) or re.search(r"useFocusTrap|focusTrap|trapFocus", src)
    restores = re.search(r"activeElement", src)
    assert traps and restores
