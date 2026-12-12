"""BACKLOG «גבי מכירות» (D16): נוסח הפתיחה של המשפטי (team/legal-answer-D16-phone-calls.md §5) משולב בתסריט
השיחה, ויש רשימת «לא להתקשר שוב».

- בתסריט §1 יש פתיחה לשיחה קרה שאומרת מאיפה המספר ושאפשר להימחק, ומבטיחה לא להתקשר שוב.
- sales/do-not-contact.md הוא **תבנית בלבד**: הרשימה עצמה נשמרת אצל מאיר, מחוץ לריפו. בקובץ אין מספר טלפון
  או מייל (git שומר היסטוריה לנצח, ומספר שביקש להימחק לא יכול לשבת בה).
- D16, תוכנית הפנייה ודף 5 הדקות מפנים לרשימה, והבדיקה מולה היא צעד חובה לפני כל פנייה.
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SALES = ROOT / "sales"


def _read(name: str) -> str:
    return (SALES / name).read_text(encoding="utf-8")


def test_call_script_cold_opener_from_legal_answer():
    opening = _read("call-script.md").split("## 1. פתיחה", 1)[1].split("\n## ", 1)[0]
    m = re.search(r"\*\*פתיחה בשיחה קרה[^*]*\*\*[^\n]*", opening)
    assert m, "אין פתיחה לשיחה קרה ב-§1"
    line = m.group(0)
    assert "[מקור" in line, "הפתיחה לא אומרת מאיפה המספר"
    assert "מוריד אותך מהרשימה" in line and "לא אתקשר שוב" in line


def test_do_not_contact_is_a_template_without_personal_data():
    t = _read("do-not-contact.md")
    assert "מחוץ לריפו" in t and "לפני כל פנייה" in t
    assert not re.search(r"0\d{1,2}[- ]?\d{7}|05\d[- ]?\d{3}[- ]?\d{4}|\+972", t), "מספר טלפון בתבנית"
    assert not re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", t), "כתובת מייל בתבנית"


def test_every_contact_path_points_at_the_list():
    for f in ("outreach-drafts.md", "cold-outreach.md", "MEIR-5MIN.md", "call-script.md"):
        assert "do-not-contact.md" in _read(f), f"{f} לא מפנה לרשימת «לא להתקשר שוב»"
