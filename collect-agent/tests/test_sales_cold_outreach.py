"""תיקון ראש הצוות (6.12): **למאיר אין מעגל אישי** של מכרים או אנשי קשר. כל ערוץ שנשען על «מכר», «המעגל
האישי» או «הרו״ח/הספר/המוסך של מאיר» אינו ערוץ אמיתי. התוכנית נבנתה מחדש כפנייה לעסקים שמאיר לא מכיר
(sales/cold-outreach.md), ושום פנייה לא יוצאת בלי ✅ של מאיר לאותו עסק.

- אין בחומרי המכירות המלצה שנשענת על מעגל אישי. שורה שמסמנת ערוץ כזה כ-❌ (לא זמין) מותרת.
- בתוכנית יש: שער ✅, סיווג §30א לכל ערוץ, סדר פעולות לפי שבועות, מדדים, וכללי עצירה.
- כל ערוץ בתוכנית מצביע על נוסח קיים (D#) בטיוטות.
- דף 5 הדקות והחבילה מפנים לתוכנית ב-S6.
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SALES = ROOT / "sales"
PERSONAL = re.compile(r"מעגל האישי|המעגל שלך|מהמעגל|מעגל שני|עם מכר|מכר[ים]?\b|של העסק של מאיר|"
                      r"שמאיר (?:והצוות|או הצוות)|מהמעגל האישי|שיחה אחרי היכרות|היכרות אישית|אני לקוח שלך")


def _plan() -> str:
    p = SALES / "cold-outreach.md"
    assert p.exists(), "אין sales/cold-outreach.md"
    return p.read_text(encoding="utf-8")


def test_no_recommendation_relies_on_a_personal_network():
    bad = []
    for p in [*SALES.glob("*.md"), ROOT / "team/sales.md"]:
        for n, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            if PERSONAL.search(line) and "❌" not in line:
                bad.append(f"{p.relative_to(ROOT)}:{n}")
    assert not bad, bad


def test_plan_has_gate_legal_class_sequence_metrics_and_stop_rules():
    plan = _plan()
    assert "✅ של מאיר" in plan and "שום פנייה" in plan
    channels = re.findall(r"^\| (C\d+) \|(.*)$", plan, re.M)
    assert len(channels) >= 4, channels
    for cid, row in channels:
        assert re.search(r"🟢|🟡|🔴", row), f"{cid}: בלי סיווג §30א"
        assert re.search(r"\bD\d+\b", row), f"{cid}: בלי נוסח"
    assert re.search(r"שבוע 1", plan) and re.search(r"שבוע 2", plan)
    assert "## מדדים" in plan and "## כללי עצירה" in plan
    assert "הערכה" in plan, "המשפך חייב להיות מסומן כהערכה, לא עובדה"


def test_every_channel_script_exists_in_drafts():
    drafts = set(re.findall(r"^### (D\d+) ·", (SALES / "outreach-drafts.md").read_text(encoding="utf-8"), re.M))
    used = set(re.findall(r"\bD\d+\b", _plan()))
    assert used <= drafts, sorted(used - drafts)


def test_brief_and_package_point_s6_at_the_plan():
    for f in ("MEIR-5MIN.md", "PACKAGE.md"):
        s6 = next(ln for ln in (SALES / f).read_text(encoding="utf-8").splitlines() if ln.startswith("| S6 |"))
        assert "cold-outreach.md" in s6, f"{f}: S6 לא מפנה לתוכנית"
