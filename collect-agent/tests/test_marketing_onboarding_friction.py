"""העברת מחקר H11 (חיכוך באונבורדינג, 17.12): מקורות החשבוניות ו«10 דקות» בשיווק — כמו בשוק, לא כמו שקיווינו.

הממצאים (`team/research-onboarding-friction.md` §2 G4–G5, `team/market.md` §2.6–§2.8):
  • EZcount — ה-API הציבורי לא מאפשר לקרוא חשבוניות (נשלל סופית במקורות הציבוריים) ⇒ בפועל ייבוא קובץ.
  • רווחית — ה-API אצלם הוא תוסף בתשלום (₪199 + מע״מ לחודש, יותר ממחיר גבי) ⇒ לומר את זה, ולהציע קובץ.
  • iCount — ה-API לא כלול במסלול Express. morning — Best ומעלה, והמפתח הסודי מוצג פעם אחת.
  • «בערך 10 דקות» — בלי אימות שם השולח ל-SMS (וידאו + תעודה מזהה, זמן לא מפורסם) זו הבטחה שלא תתקיים.
נועל: שני דפי הנחיתה, מייל הניסיון של יום 0 וערכת הבטא אומרים את זה; ו«10 דקות» לא מופיע בלי ההסתייגות.
(«EZcount בבדיקה מול הספק» נשאר כל עוד זה הנוסח במוצר — `web/src/lib/settings.ts`, נעול ב-test_marketing_sources.)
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
    assert "רווחית: ה-API אצלם הוא תוסף בתשלום, ולכן אפשר גם לייבא קובץ" in faq
    assert "EZcount: בבדיקה מול הספק, ובינתיים בייבוא קובץ CSV" in faq
    assert "ב-iCount ה-API לא כלול במסלול Express" in faq
    assert "ייתכן שנדרש מסלול Best ומעלה ב-morning; יש לאמת מול הספק" in faq   # נוסח מאיר
    assert "iCount ורווחית; EZcount" not in faq, "הנוסח הישן הציג את רווחית כאילו API בלי תנאי"


def test_day0_email_and_beta_welcome_guide_the_key_and_csv():
    mail = (ROOT / "marketing/emails-trial.md").read_text(encoding="utf-8")
    day0 = mail[mail.index("## 1 · יום 0"):mail.index("## 2 · ")]
    for phrase in ("אזור אישי ← כלים למפתחים ← מפתחות API", "המפתח הסודי מוצג פעם אחת בלבד",
                   "הכנסות ← חיובים פתוחים ← הורדת דוח חייבים", "ברווחית ה-API הוא תוסף בתשלום אצלם",
                   "EZcount בבדיקה מול הספק, ובינתיים בייבוא קובץ"):
        assert phrase in day0, phrase
    kit = (ROOT / "team/beta-kit.md").read_text(encoding="utf-8")
    assert "ברווחית ה-API הוא תוסף בתשלום אצלם" in kit and "המפתח הסודי מוצג פעם אחת בלבד" in kit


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
