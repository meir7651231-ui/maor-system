"""טביעת הקוד של חיבור: על איזה קוד רץ דוח חוזה. בלי רשת, בלי DB.

מנהל 761 (ℹ️ של 746): דוח חוזה נקי לא היה קשור לגרסת הקוד. מי שהריץ את הבדיקה מול ה-sandbox, תיקן
אחר כך את ה-client, והגיש לשער את הדוח הישן — עבר. מעכשיו הסקריפט כותב בדוח `code` (טביעה של קובצי
החיבור) ו-`commit` (לקריאה בלבד), ו-`app/golive.py` משווה את `code` לקוד שעל הדיסק.

למה טביעת קבצים ולא השוואת commit: commit משתנה בכל עדכון מסמך, והדוח היה פג כל שעה. הטביעה משתנה רק
כשאחד מקובצי החיבור משתנה, ועובדת גם בלי git (שרת פריסה) וגם על עץ עם שינויים שלא נכנסו ל-commit.
"""
from __future__ import annotations

import hashlib
import re
import subprocess  # nosec B404 — רק `git rev-parse HEAD`, ארגומנטים קבועים
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# הקבצים שהדוח מוכיח: ה-client שמדבר עם הספק, השכבה שמתחתיו, הסקריפט שבודק — וגם מודולי האפליקציה
# שה-client מייבא כדי לבנות בקשה או למפות תשובה (מנהל 762, מבקר 505 JJJJJJJJJJ: שינוי ב-`clean_doc_number` /
# `clean_email` / `loads_obj` / `normalize_il_phone` משנה את מה שנשלח לספק או נקלט ממנו). נעול בשתי בדיקות:
# מול ה-import-ים של הסקריפטים (test_mgr761) ומול ה-import-ים הפנימיים של כל קובץ ברשימה (test_mgr762).
CONTRACT_CODE: dict[str, tuple[str, ...]] = {
    "gi": ("app/greeninvoice.py", "app/integrations/base.py", "scripts/gi_contract_check.py",
           "app/security.py", "app/contact.py", "app/jsonsafe.py", "app/integrations/sources.py"),
    "019": ("app/integrations/sms.py", "app/integrations/base.py", "app/integrations/http.py",
            "scripts/sms019_contract_check.py", "app/contact.py", "app/jsonsafe.py"),
}

# מודולים שקובץ ברשימה מייבא ואינם בטביעה, בכוונה. config: מיובא רק בשביל SafetyError, ומשתנה ביום העלייה עצמו
# (היה פוסל כל דוח ברגע שמדליקים את השליחה האמיתית). שלושת ה-clients האחרים: `sources.build_source` מייבא אותם
# כדי לבנות מקור של ספק אחר; הם לא רצים במסלול של חשבונית ירוקה. tlds / compliance: `security.py` מייבא
# אותם בתוך פונקציות של ניקוי שם לקוח ושל הסתרת מספר מסמך מהחייב — לא במסלול של `clean_doc_number` שהמיפוי קורא.
NOT_IN_MARK: frozenset[str] = frozenset({
    "app/config.py", "app/integrations/ezcount.py", "app/integrations/icount.py", "app/integrations/rivhit.py",
    "app/tlds.py", "app/compliance.py"})

# מתג העלייה עצמו לא נספר: הופכים אותו *אחרי* דוח נקי, וההיפוך לא אמור לפסול את הדוח שהתיר אותו.
_SWITCH_LINE = re.compile(rb"^CONTRACT_VERIFIED_019[ \t]*=.*$", re.M)
_GIT_TIMEOUT = 5


def code_mark(kind: str, root: Path | None = None) -> str:
    """sha256 (hex) על שמות ותוכן קובצי החיבור. קובץ חסר / לא נקרא ⇒ "" (השער חוסם על טביעה ריקה)."""
    base = ROOT if root is None else root
    h = hashlib.sha256()
    for rel in CONTRACT_CODE[kind]:
        try:
            data = (base / rel).read_bytes()
        except OSError:
            return ""
        data = _SWITCH_LINE.sub(b"CONTRACT_VERIFIED_019 = <switch>", data.replace(b"\r\n", b"\n"))
        h.update(rel.encode() + b"\0" + str(len(data)).encode() + b"\0" + data)
    return h.hexdigest()


def git_commit(root: Path | None = None) -> str:
    """ה-commit שעליו רץ הדוח, לקריאה בלבד (השער לא משווה אותו). אין git / לא מאגר ⇒ ""."""
    try:
        out = subprocess.run(  # noqa: S603  # nosec B603 B607 — פקודה קבועה, בלי קלט חיצוני
            ["git", "rev-parse", "HEAD"],  # noqa: S607
            cwd=ROOT if root is None else root, capture_output=True, text=True,
            timeout=_GIT_TIMEOUT, check=False)
    except (OSError, subprocess.SubprocessError):
        return ""
    sha = out.stdout.strip()
    return sha if out.returncode == 0 and re.fullmatch(r"[0-9a-f]{40,64}", sha) else ""
