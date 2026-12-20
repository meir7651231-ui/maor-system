"""חומרי המכירה והבטא מול מחקר חיכוך האונבורדינג (team/research-onboarding-friction.md, market.md §2.8, H5/H11).

הממצאים שנוגעים להבטחות של מוכר: ב-morning ה-API רק ב-Best ומעלה והסוד מוצג פעם אחת; אימות שם השולח ל-SMS
איטי וזמנו לא ידוע (⇒ «10 דקות» הוא לחיבור בלבד, ובינתיים מייל); EZcount וריווחית = ייבוא קובץ, iCount = API רק
מ-Advanced; החשש המתועד = תזכורת ללקוח ששילם (אצלנו: בדיקה חוזרת לפני שליחה). ייבוא ישיר של דוח «חיובים פתוחים»
של morning לא נבדק בקוד ⇒ אסור להבטיח.

נועל: (1) כל קובץ מכירות או ערכת הבטא שמבטיח «10 דקות» לחיבור מזכיר גם את אימות שם השולח. (2) אין הבטחת API
ל-EZcount/ריווחית, «בבדיקה מול הספק», או קליטה ישירה של «חיובים פתוחים». (3) התסריט שואל על המסלול ועונה על
«כבר שילם», «כמה זמן» ו-EZcount/ריווחית/iCount; החבילה מגבה את «כבר שילם» בבדיקה.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SALES = ROOT / "sales"
FILES = sorted([*SALES.glob("*.md"), *SALES.glob("print/*.html"), ROOT / "team/beta-kit.md"])
SENDER = "אימות שם השולח ל-SMS"


def _body(path: Path) -> str:
    """בלי רשימות «אסור לטעון/לומר», שמצטטות ניסוחים אסורים כדי לאסור אותם."""
    t = path.read_text(encoding="utf-8")
    t = re.sub(r"### מה \*\*אסור\*\* לטעון.*?(?=\n## )", "", t, flags=re.S)
    t = re.sub(r"## 6\. ❌ אסור לומר.*?(?=\n## )", "", t, flags=re.S)
    return re.sub(r"^\*\*לא לומר:\*\*.*$", "", t, flags=re.M)


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.name)
def test_ten_minutes_to_connect_always_comes_with_sender_verification(path):
    for ln in _body(path).splitlines():
        if re.search(r"(חיבור|לחיבור|שנחבר)[^.]{0,40}10 דקות|10 דקות[^.]{0,20}(לחיבור|יחד)", ln):
            assert SENDER in ln or "אימות שם שולח" in ln or "לא כולל אימות" in ln, f"{path.name}: «{ln.strip()[:90]}»"


BAD = {
    "EZcount ב-API / בבדיקה": r"EZcount\s+בבדיקה|EZcount[^.\n]{0,30}מפתח API|מפתח API[^.\n]{0,60}EZcount",
    "API לריווחית": r"(?:iCount\s+או\s+)?רווחית;|מפתח API[^.\n(]{0,40}ר[ו]?ווחית",
    "«ה-AI לא יכול לשלוח» (H12, לא נבדק)": r"(?:AI|ChatGPT|Claude|Gemini|עוזר)[^.\n|]{0,25}לא\s+(?:יכול|מסוגל)\s+לשלוח",
    "MCP כהשוואה בשם (H12)": r"MCP",
    "קליטה ישירה של «חיובים פתוחים»": r"חיובים פתוחים[^.\n]{0,40}(?:נקלט|מתחבר|ישירות)",
}


@pytest.mark.parametrize("path", [p for p in FILES if p.name != "beta-kit.md"], ids=lambda p: p.name)
def test_no_connection_promise_against_the_research(path):
    """beta-kit.md של השיווק: את מייל הקליטה הם יישרו ל-H11 ונעלו אצלם (edcae939); כאן רק חומרי המכירות."""
    t = _body(path)
    bad = [f"{k}: «{m.group(0)}»" for k, rx in BAD.items() for m in re.finditer(rx, t)]
    assert not bad, f"{path.name}: {bad}"


def test_bad_patterns_catch_the_old_beta_kit_wording():
    """בקרה: הנוסח הישן ב-beta-kit (לפני H11) היה נתפס."""
    old = "ליצור מפתח API במערכת החשבוניות שלך (חשבונית ירוקה, iCount או רווחית; EZcount בבדיקה מול הספק)."
    assert all(re.search(BAD[k], old) for k in ("EZcount ב-API / בבדיקה", "API לריווחית"))
    assert re.search(BAD["«ה-AI לא יכול לשלוח» (H12, לא נבדק)"], "בניגוד לגבי, ChatGPT לא יכול לשלוח הודעות")


def test_script_and_package_answer_the_onboarding_fears():
    script = (SALES / "call-script.md").read_text(encoding="utf-8")
    assert "באיזה מסלול?" in script and "Best ומעלה" in script and "מוצג פעם אחת" in script
    rows = {ln.split("|")[1].strip(): ln for ln in script.splitlines() if ln.startswith('| "')}
    assert "בודק שוב את החשבונית" in rows['"ומה אם הלקוח כבר שילם?"']
    when = rows['"כמה זמן להתחיל?"']
    assert "אימות שם שולח" in when and "במייל" in when and "הזמן משתנה" in when
    sys_row = rows['"אני עובד עם EZcount / ריווחית / iCount"']
    assert "מייבאים קובץ" in sys_row and "Advanced" in sys_row and "Express" in sys_row
    pkg = (SALES / "PACKAGE.md").read_text(encoding="utf-8")
    assert "`tests/test_legal_requirements.py::test_r4_status_closed_at_source_cancels`" in pkg
    assert "בלי טלפון ובלי מייל" in pkg and "team/research-onboarding-friction.md" in pkg
    ai = rows['"אני פשוט אשאל את ChatGPT מי לא שילם"']
    for must in ("שולח את ההודעה עצמה", "ב-SMS ובמייל", "בשם העסק", "קישור תשלום", "אפשרות הסרה",
                 "בין 08:00 ל-20:00", "בודק שוב את החשבונית", "אישור לכל הודעה", "עוצר אחרי 3"):
        assert must in ai, must
    assert ai in (ROOT / "team/sales.md").read_text(encoding="utf-8"), "H12: גם בטבלת ההתנגדויות של team/sales.md"
    brief = (SALES / "MEIR-5MIN.md").read_text(encoding="utf-8")
    assert "«ומה אם הלקוח כבר שילם?»" in brief and "«כמה זמן להתחיל?»" in brief
