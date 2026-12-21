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


@pytest.mark.parametrize("path", [p for p in FILES if p.name != "beta-kit.md"], ids=lambda p: p.name)
def test_ezcount_only_as_file_import_like_marketing(path):
    """שיווק 90389f1b: EZcount = «דרך ייבוא קובץ CSV (אין להם API לקריאת חשבוניות)». אותו כלל כמו
    test_marketing_sources: כל אזכור של EZcount במכירות — «קובץ»/CSV בסביבה, ובלי «בבדיקה» (מחוץ לרשימת האיסורים)."""
    t = _body(path)
    for m in re.finditer(r"EZcount", t):
        ctx = t[max(0, m.start() - 80): m.end() + 80]
        assert "בבדיקה" not in ctx, (path.name, ctx)
        if re.search(r"API|חיבור|מתחבר|עובד עם|מפתח", ctx):   # הקשר חיבור (לא ניתוח מתחרים)
            assert "קובץ" in ctx or "CSV" in ctx, (path.name, ctx)


def test_coverage_line_matches_the_product_wording():
    """הניסוח בחבילה = השורה שבעל העסק רואה בהגדרות (web/src/lib/contactCoverage.ts)."""
    ui = (ROOT / "web/src/lib/contactCoverage.ts").read_text(encoding="utf-8")
    assert "עם נייד · ${mail} מייל בלבד · ${none} בלי פרטי קשר" in ui and "מתוך ${invoicesHe(total)}" in ui
    assert "לא תצא תזכורת" in ui and "טלפון קווי לא מספיק ל-SMS" in ui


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
    assert "`tests/test_h10_r4_contact_coverage.py::test_coverage_counts_per_open_invoice`" in pkg
    assert "«מתוך N חשבוניות פתוחות: X עם נייד · Y מייל בלבד · Z בלי פרטי קשר»" in pkg
    assert "בלי טלפון ובלי מייל" in pkg and "team/research-onboarding-friction.md" in pkg
    cov = rows['"חלק מהלקוחות שלי בלי טלפון או מייל"']
    for must in ("מתוך N חשבוניות פתוחות", "כמה עם נייד", "מייל בלבד", "בלי פרטי קשר", "לא תצא תזכורת", "קווי"):
        assert must in cov, must
    ai = rows['"אני פשוט אשאל את ChatGPT מי לא שילם"']
    for must in ("שולח את ההודעה עצמה", "ב-SMS ובמייל", "בשם העסק", "קישור תשלום", "אפשרות הסרה",
                 "בין 08:00 ל-20:00", "בודק שוב את החשבונית", "אישור לכל הודעה", "עוצר אחרי 3"):
        assert must in ai, must
    assert ai in (ROOT / "team/sales.md").read_text(encoding="utf-8"), "H12: גם בטבלת ההתנגדויות של team/sales.md"
    brief = (SALES / "MEIR-5MIN.md").read_text(encoding="utf-8")
    assert "«ומה אם הלקוח כבר שילם?»" in brief and "«כמה זמן להתחיל?»" in brief


def test_beta_kit_connection_checklist_matches_research_and_product():
    """H1 + חיבורים a9fa8f7f: רשימת החיבור (beta-kit §2) — המסלול, הסוד, הכיסוי ושם השולח."""
    kit = (ROOT / "team/beta-kit.md").read_text(encoding="utf-8")
    sec = kit[kit.index("## 2. רשימת חיבור"):kit.index("\n## 3.")]
    for must in ("Best ומעלה", "Advanced ומעלה", "מוצג פעם אחת", "ייבוא קובץ CSV",
                 "«מתוך N חשבוניות פתוחות: X עם נייד · Y מייל בלבד · Z בלי פרטי קשר»", "טלפון קווי",
                 "שם שולח ל-SMS", "מתחילים במייל"):
        assert must in sec, must
    nums = [int(r.split("|")[1]) for r in sec.splitlines() if re.match(r"^\| \d+ \|", r)]
    assert nums == list(range(1, len(nums) + 1)), nums


def test_h2_threshold_is_an_estimate_not_a_gate():
    """H2: הסף (~13 פתוחות בחודש) נשאל ונרשם, מסומן «הערכה», ולא פוסל ולא מבטיח חיסכון."""
    script = (SALES / "call-script.md").read_text(encoding="utf-8")
    q = next(ln for ln in script.splitlines() if ln.startswith('2. "בערך כמה חשבוניות פתוחות'))
    for must in ("כמה חדשות נפתחות בחודש", "הערכה, מחקר H2", "13", "לא פוסלים", "לא מבטיחים"):
        assert must in q, must
    plan = (ROOT / "team/sales.md").read_text(encoding="utf-8")
    assert "סף כלכלי (הערכה, מחקר H2" in plan and "ולא נפסל" in plan


# ── משפט 20.12 §5 (team/legal-rulings-2026-12-20.md): הערות נוסח M-1/M-2/M-3 + שארית H11 ב-beta-kit (05985f7e) ──
LEGAL_FILES = [*FILES, ROOT / "team/messaging.md"]


@pytest.mark.parametrize("path", LEGAL_FILES, ids=lambda p: p.name)
def test_m3_sender_id_requirement_attributed_to_the_provider(path):
    """M-3: המקור הוא ספק ההודעות שמצטט הנחיה — לא לייחס לרגולטור דרישה שלא ראינו במקור."""
    t = _body(path)
    for m in re.finditer(r"לפי דרישת משרד התקשורת|בעקבות רגולציה של משרד התקשורת", t):
        raise AssertionError(f"{path.name}: «{m.group(0)}» ⇒ «לפי דרישת ספק ההודעות (על פי הנחיית משרד התקשורת)»")
    for m in re.finditer(r"משרד התקשורת", t):
        ctx = t[max(0, m.start() - 60): m.end() + 10]
        assert "ספק ההודעות" in ctx or "ספק" in ctx, (path.name, ctx)


@pytest.mark.parametrize("path", LEGAL_FILES, ids=lambda p: p.name)
def test_m1_no_factual_claims_about_a_third_party_product(path):
    """M-1: «אין להם API» = תיאור מוצר של עסק אחר ⇒ מנסחים מצדנו («דרך ייבוא קובץ CSV»)."""
    t = _body(path)
    bad = re.findall(r"אין להם API[^.\n|)]{0,30}|ל-EZcount אין API[^.\n|)]{0,30}", t)
    assert not bad, f"{path.name}: {bad}"


def test_m1_vendor_plan_and_price_claims_are_dated_in_the_script():
    script = (SALES / "call-script.md").read_text(encoding="utf-8")
    row = next(ln for ln in script.splitlines() if ln.startswith('| "אני עובד עם EZcount / ריווחית / iCount"'))
    assert row.count("נכון ל-12.2026") == 2 and "לפי המחירון שלהם" in row


def test_m2_messaging_allowed_line_has_the_caveat():
    msg = (ROOT / "team/messaging.md").read_text(encoding="utf-8")
    assert "מתחבר לחשבונית ירוקה / iCount / רווחית" not in msg
    assert "עובד עם חשבונית ירוקה ו-iCount (במסלולים מתאימים), ועם רווחית ו-EZcount דרך קובץ" in msg


def test_h11_residue_beta_kit_icount_and_rivhit_have_their_caveats():
    """05985f7e: ב-beta-kit (מייל הקליטה, רשימת החיבור, סעיף הגישה) iCount תמיד עם «Advanced», ורווחית
    כמקור API תמיד עם «תוסף»."""
    kit = (ROOT / "team/beta-kit.md").read_text(encoding="utf-8")
    for anchor in ("> 1. ליצור מפתח API", "| 1 | מפתח API נוצר", "4. **גישה:**"):
        line = next(ln for ln in kit.splitlines() if ln.startswith(anchor))
        if "iCount" in line:
            assert "Advanced" in line or "במסלול שבו יש API" in line, (anchor, line[:120])
        if re.search(r"רווחית|ריווחית", line):
            assert "תוסף" in line, (anchor, line[:120])


def test_beta_kit_lines_24_and_91_name_the_api_tiers():
    """פער-מדרגות (מחקר 21.12): מייל הקליטה (צעד 1) וסעיף הגישה (§6.4) חייבים לנקוב
    במסלולים מ-market.md — morning ‏Best ומעלה, iCount ‏Advanced ומעלה — ולא «במסלול שבו יש API»."""
    kit = (ROOT / "team" / "beta-kit.md").read_text(encoding="utf-8")
    step1 = [ln for ln in kit.splitlines() if ln.startswith("> 1. ליצור מפתח API")]
    access = [ln for ln in kit.splitlines() if ln.startswith("4. **גישה:**")]
    assert step1 and access
    for ln in step1 + access:
        assert "Best ומעלה" in ln and "Advanced ומעלה" in ln and "תוסף בתשלום" in ln, ln
        assert "במסלול שבו יש API" not in ln, ln
