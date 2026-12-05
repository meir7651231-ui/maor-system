"""דף 5 הדקות של מאיר (sales/MEIR-5MIN.md): כל מה שמאיר צריך כדי להכריע, להדגים ולנהל שיחה ראשונה — בדף
אחד, **שלא יכול לסטות מהחומרים המלאים**:

- כל חתימה S1…Sn שבחבילה מופיעה בדף, עם ☐ ועם ההמלצה. חתימה חדשה בחבילה בלי שורה בדף ⇒ נכשל.
- כל שלב בדף ההדגמה הוא שלב קיים ב-sales/demo-script.md (שמאומת מול הדמו ב-web/e2e/sales-demo.mjs).
- כל התנגדות בדף קיימת בתסריט השיחה המלא, ומענה למתחרה = אישור לכל הודעה + תשובות לבעל העסק + עצירה אחרי 3,
  בלי SMS/שבת כיתרון (market.md §1.6).
- מחיר מלא, «טיוטה – לבדיקת עו״ד», בלי הבטחה, בלי «כל קובץ», ו-WhatsApp רק ברשימת «לא לומר».
- נקרא ב-5 דקות: עד 700 מילים.
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BRIEF_PATH = ROOT / "sales/MEIR-5MIN.md"
PKG = (ROOT / "sales/PACKAGE.md").read_text(encoding="utf-8")
DEMO = (ROOT / "sales/demo-script.md").read_text(encoding="utf-8")
CALL = (ROOT / "sales/call-script.md").read_text(encoding="utf-8")


def _brief() -> str:
    assert BRIEF_PATH.exists(), "אין sales/MEIR-5MIN.md"
    return BRIEF_PATH.read_text(encoding="utf-8")


def _section(text: str, title: str) -> str:
    part = text.split(title, 1)[1]
    return part.split("\n## ", 1)[0]


def test_every_package_signature_is_in_the_brief_with_a_box():
    brief = _brief()
    sigs = re.findall(r"^\| (S\d+) \|", PKG, re.M)
    rows = {m.group(1): m.group(0) for m in re.finditer(r"^\| (S\d+) \|.*$", brief, re.M)}
    assert sigs and set(sigs) == set(rows), (sorted(set(sigs) - set(rows)), sorted(set(rows) - set(sigs)))
    assert all("☐" in r for r in rows.values()), "חתימה בלי ☐"


def test_demo_steps_exist_in_the_verified_demo_script():
    demo_steps = set(re.findall(r"^\| (S\d+) \|", DEMO, re.M))
    used = set(re.findall(r"\bדמו (S\d+)\b", _brief()))
    assert used, "הדף לא מפנה לשלבי ההדגמה"
    assert used <= demo_steps, sorted(used - demo_steps)


def test_objections_exist_in_full_script_and_competitors_use_real_differentiators():
    objections = re.findall(r"^- «([^»]+)» ⇒ (.+)$", _section(_brief(), "## 3."), re.M)
    assert len(objections) >= 5, objections
    call_objs = [r.split("|")[1] for r in CALL.splitlines() if r.startswith('| "')]
    for q, a in objections:
        assert any(q.strip() in o for o in call_objs), f"«{q}» לא קיים בתסריט המלא"
        if re.search(r"morning|iCount|Invoice4U", q):
            assert not re.search(r"SMS|שבת|חג", a), f"«{q}»: SMS/שבת כיתרון"
            assert "אישור" in a and "תשוב" in a and "3" in a, f"«{q}»: חסר בידול"


def test_price_drafts_and_forbidden_wording():
    brief = _brief()
    assert "₪119 לחודש או ₪1,190 לשנה" in brief and "כולל מע״מ ככל שחל" in brief
    assert "טיוטה – לבדיקת עו״ד" in brief
    allowed = _section(brief, "## 3.").split("לא לומר", 1)[0] + brief.split("## 3.", 1)[0]
    for bad in ("מובטח", "WhatsApp", "וואטסאפ", "נגבה בשבילך", "כל קובץ", "הוצל״פ"):
        assert bad not in allowed, f"ניסוח אסור מחוץ לרשימת «לא לומר»: {bad}"


def test_readable_in_five_minutes():
    words = len(re.findall(r"\S+", _brief()))
    assert words <= 700, f"{words} מילים — לא נקרא ב-5 דקות"
