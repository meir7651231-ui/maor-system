"""העברת מחקר H11 (חיכוך באונבורדינג, 17.12): מקורות החשבוניות ו«10 דקות» בשיווק — כמו בשוק, לא כמו שקיווינו.

הממצאים (`team/research-onboarding-friction.md` §2 G4–G5, `team/market.md` §2.6–§2.8):
  • EZcount — ה-API הציבורי לא מאפשר לקרוא חשבוניות (נשלל סופית במקורות הציבוריים) ⇒ בפועל ייבוא קובץ.
  • רווחית — ה-API אצלם הוא תוסף בתשלום (₪199 + מע״מ לחודש, יותר ממחיר גבי) ⇒ לומר את זה, ולהציע קובץ.
  • iCount — ה-API לא כלול במסלול Express. morning — Best ומעלה, והמפתח הסודי מוצג פעם אחת.
  • «בערך 10 דקות» — בלי אימות שם השולח ל-SMS (וידאו + תעודה מזהה, זמן לא מפורסם) זו הבטחה שלא תתקיים.
נועל: שני דפי הנחיתה, מייל הניסיון של יום 0 וערכת הבטא אומרים את זה; ו«10 דקות» לא מופיע בלי ההסתייגות.
(20.12, מקשר: גם «EZcount בבדיקה» לא כן — §2.7 «נשלל סופית» ⇒ «דרך ייבוא קובץ CSV».
התווית במוצר, `settings.ts`, אצל העיצוב.)
"""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
FAQ_PAGES = ["marketing/landing/index.html", "web/src/pages/Landing.tsx"]


def _faq(rel):
    t = (ROOT / rel).read_text(encoding="utf-8")
    return t[t.index("עם אילו מערכות חשבוניות"):][:900]


@pytest.mark.parametrize("rel", FAQ_PAGES)
def test_sources_answer_matches_the_market(rel):
    faq = _faq(rel)
    # משפט 20.12 §5 M-1: על מוצר של צד שלישי מנסחים מצדנו, עם תאריך ומקור
    assert "רווחית: חיבור אוטומטי דרך תוסף בתשלום אצל רווחית (לפי המחירון שלהם, נכון ל-12.2026), או ייבוא קובץ" in faq
    assert "EZcount: דרך ייבוא קובץ CSV." in faq
    assert "ב-iCount ה-API לא כלול במסלול Express (נכון ל-12.2026, לפי התיעוד הציבורי)" in faq
    assert "ייתכן שנדרש מסלול Best ומעלה ב-morning; יש לאמת מול הספק" in faq   # נוסח מאיר
    assert "iCount ורווחית; EZcount" not in faq, "הנוסח הישן הציג את רווחית כאילו API בלי תנאי"


def test_day0_email_and_beta_welcome_guide_the_key_and_csv():
    mail = (ROOT / "marketing/emails-trial.md").read_text(encoding="utf-8")
    day0 = mail[mail.index("## 1 · יום 0"):mail.index("## 2 · ")]
    for phrase in ("אזור אישי ← כלים למפתחים ← מפתחות API", "המפתח הסודי מוצג פעם אחת בלבד",
                   "הכנסות ← חיובים פתוחים ← הורדת דוח חייבים",
                   "ברווחית החיבור האוטומטי הוא תוסף בתשלום אצל רווחית, לפי המחירון שלהם נכון ל-12.2026",
                   "ב-EZcount דרך ייבוא קובץ"):
        assert phrase in day0, phrase
    kit = (ROOT / "team/beta-kit.md").read_text(encoding="utf-8")
    # ערכת הבטא משותפת עם המכירות (05985f7e): בודקים משמעות, לא ניסוח מדויק
    assert "תוסף בתשלום" in kit and "נכון ל-12.2026" in kit and "המפתח הסודי מוצג פעם אחת בלבד" in kit


@pytest.mark.parametrize("rel", ["marketing/emails-trial.md", "team/beta-kit.md", "marketing/landing/index.html",
                                 "web/src/pages/Landing.tsx", "marketing/posts.md", "team/messaging.md",
                                 "marketing/faq/build.py", "marketing/landing/for/build.py"])
def test_ten_minutes_never_without_the_sender_id_caveat(rel):
    """«10 דקות» = לחיבור. אימות שם השולח ל-SMS לוקח עוד זמן ⇒ אותה פסקה אומרת את זה (או שהמספר לא מופיע)."""
    t = (ROOT / rel).read_text(encoding="utf-8")
    for m in re.finditer(r"10 דקות", t):
        section = t[max(0, t.rfind("\n## ", 0, m.start())):][:1500]
        assert "שם השולח" in section and "במייל" in section, f"{rel}: «10 דקות» בלי הסתייגות שם השולח"


def test_research_sources_still_say_so():
    market = (ROOT / "team/market.md").read_text(encoding="utf-8")
    research = (ROOT / "team/research-onboarding-friction.md").read_text(encoding="utf-8")
    assert "₪199" in market and "נשלל סופית" in market and "Express" in market
    assert "מוצג פעם אחת בלבד" in research and "חיובים פתוחים" in research and "R8." in research


MARKETING_TEXTS = [*(ROOT / "marketing").glob("*.md"), *(ROOT / "marketing/seo").glob("*.md"),
                   ROOT / "marketing/landing/index.html", *(ROOT / "marketing/landing/for").glob("*.html"),
                   ROOT / "marketing/faq/index.html", ROOT / "marketing/library/index.html",
                   ROOT / "web/src/pages/Landing.tsx", ROOT / "team/messaging.md", ROOT / "team/beta-kit.md",
                   *(ROOT / "sales").glob("*.md")]


@pytest.mark.parametrize("p", MARKETING_TEXTS, ids=lambda p: p.relative_to(ROOT).as_posix())
def test_ezcount_is_never_presented_as_pending_or_api(p):
    """§2.7: ה-API של EZcount «נשלל סופית — רק הפקה». «בבדיקה מול הספק» מרמז שיבוא חיבור ⇒ אסור בשיווק;
    אזכור בהקשר חיבור מגיע עם «קובץ»."""
    t = p.read_text(encoding="utf-8")
    for m in re.finditer(r"EZcount", t):
        ctx = t[max(0, m.start() - 60): m.end() + 80]
        assert "בבדיקה" not in ctx, f"{p.name}: «בבדיקה» ליד EZcount — {ctx}"
        if re.search(r"API|מתחבר|חיבור|עובד עם|מערכות חשבוניות", ctx):   # הקשר של חיבור (לא השוואת מתחרים)
            assert "קובץ" in ctx or "CSV" in ctx, f"{p.name}: EZcount בהקשר חיבור בלי «קובץ» — {ctx}"


# ── משפט 20.12 §5 (M-1 · M-2 · M-3) ⇒ בכל נכסי השיווק ───────────────────────────────────────────────────
LEGAL_M = {
    "M-1 · טענה מוחלטת על מוצר של צד שלישי": r"אין להם API",
    "M-1 · מחיר של רווחית בלי «לפי המחירון… נכון ל-»": r"תוסף בתשלום(?![^.\n]{0,40}נכון ל-)",
    "M-2 · רווחית ברשימת «מתחבר/חיבור» בלי «קובץ»": r"(?:iCount או רווחית|iCount ורווחית|iCount / רווחית)",
    "M-3 · דרישה שמיוחסת ישירות למשרד התקשורת": r"(?<!הנחיית )(?<!על פי )לפי דרישת משרד התקשורת",
}


# 21.12: המכירות תיקנו את call-script/PACKAGE (05985f7e) ⇒ גם sales/ בבדיקה.
OWN_TEXTS = MARKETING_TEXTS


@pytest.mark.parametrize("p", OWN_TEXTS, ids=lambda p: p.relative_to(ROOT).as_posix())
def test_legal_ruling_2012_wording(p):
    t = p.read_text(encoding="utf-8")
    bad = []
    for n, line in enumerate(t.splitlines(), 1):
        if "M-1" in line or "M-2" in line or "M-3" in line:   # השורה שמתעדת את הפסיקה עצמה
            continue
        bad += [f"{n}: {k}" for k, rx in LEGAL_M.items() if re.search(rx, line)]
    assert not bad, f"{p.relative_to(ROOT)}: {bad}"
