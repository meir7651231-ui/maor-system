"""צעד «אישור רשימת הפתוחות» מופיע בשיווק — ונעול לשער בקוד.

הפער: השער `open_review` דלוק כברירת מחדל במוצר (גבייה סוכן 15.11; מבקר סבב 1 #2: «פתוח בחשבונית ירוקה» ≠
«לא שולם» — ביט/העברה בלי סגירת מסמך). עד שבעל העסק עובר על הרשימה ומסמן «עדיין פתוחה» / «שולמה» לא נוצרת
אף תזכורת. השיווק תיאר «מחברים ⇒ כל בוקר רשימה ⇒ מאשרים» בלי הצעד הזה, ומייל הניסיון של יום 2 שלח את בעל
העסק ל«תור האישורים» — שבשלב הזה ריק. נועל: הצעד כתוב בדפי הנחיתה (שלב 1), במייל יום 2 (וה-CTA מוביל לרשימת
הפתוחות), בהודעת הפתיחה בבטא ובתשובה «מה אם הלקוח כבר שילם?»; והקוד עדיין עושה את זה (ברירת מחדל דלוקה,
אישור שמבחין בין פתוחה לשולמה, ובדיקות ההתנהגות של השער קיימות).
"""
import inspect
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PLACES = {
    "marketing/landing/index.html": [
        "בפעם הראשונה מסמנים ברשימה מה עדיין פתוח ומה כבר שולם, וגבי לא מזכיר על חשבונית שלא סימנת",
        "מסמנים «שולמה» ברשימת הפתוחות, וגבי לא יזכיר עליה"],
    "web/src/pages/Landing.tsx": [
        "בפעם הראשונה מסמנים ברשימה מה עדיין פתוח ומה כבר שולם, וגבי לא מזכיר על חשבונית שלא סימנתם"],
    "marketing/emails-trial.md": ["וסמן ליד כל חשבונית «עדיין פתוחה» או «שולמה»", "גבי לא מזכיר על חשבונית שלא סימנת",
                                  "**[לרשימת הפתוחות ←]**"],
    "team/beta-kit.md": ["בפעם הראשונה תעבור על רשימת החשבוניות הפתוחות ותסמן מה עדיין פתוח ומה כבר שולם"],
    # 7.12: מאמר 02 (שלב 1 שלו «לבדוק שהחשבונית באמת פתוחה» = הצעד הזה) ומאמר 05 («שילמתי»)
    "marketing/seo/02-client-didnt-pay.md": [
        "כדי שתסמן מה עדיין פתוח ומה כבר שולם (שלב 1, וגבי לא מזכיר על חשבונית שלא סימנת)"],
    "marketing/seo/05-client-says-paid.md": ["מסמנים «שולמה» ברשימת הפתוחות, וגבי לא יזכיר עליה"],
}


def test_article_02_cta_no_longer_claims_gabi_detects_unpaid():
    """«מזהה מה לא שולם» — גבי רואה מסמך פתוח, לא יודע אם שולם בביט; בעל העסק מסמן."""
    assert "מזהה מה לא שולם" not in (ROOT / "marketing/seo/02-client-didnt-pay.md").read_text(encoding="utf-8")


@pytest.mark.parametrize("rel", PLACES)
def test_open_list_step_is_described(rel):
    t = (ROOT / rel).read_text(encoding="utf-8")
    for phrase in PLACES[rel]:
        assert phrase in t, f"{rel}: חסר «{phrase}»"


def test_day2_email_does_not_send_owner_to_an_empty_queue():
    t = (ROOT / "marketing/emails-trial.md").read_text(encoding="utf-8")
    day2 = t[t.index("## 3 · יום 2"):t.index("## 4 · ")]
    assert "[לתור האישורים ←]" not in day2


def test_gate_is_on_by_default_and_distinguishes_open_from_paid():
    from app.config import Settings
    from app.service import CollectService
    assert Settings().open_review is True
    params = inspect.signature(CollectService.confirm_open_list).parameters
    assert "still_open" in params and "paid" in params


def test_gate_behaviour_tests_exist():
    """ההתנהגות עצמה (אין תזכורת לפני אישור · רק מאושרות · «שולמה» נשארת סגורה אחרי סנכרון) — שם, ב-CI."""
    t = (ROOT / "tests/test_open_list_gate.py").read_text(encoding="utf-8")
    for name in ("test_gate_is_on_by_default", "test_no_reminder_before_owner_confirms",
                 "test_only_confirmed_invoices_get_reminders", "test_marked_paid_stays_closed_after_resync"):
        assert f"def {name}(" in t, name


UNPAID = ("מוצא חשבוניות שלא שולמו", "מוצא לבד את החשבוניות שלא שולמו", "מזהה מה לא שולם",
          "מזהה חשבוניות שלא שולמו", "מוצא לבד את כל מה שלא שולם")


@pytest.mark.parametrize("rel", ["marketing/landing/index.html", "web/src/pages/Landing.tsx", "team/messaging.md",
                                 "marketing/posts.md", "marketing/faq/build.py", "marketing/faq/index.html",
                                 "team/marketing.md", "marketing/seo/02-client-didnt-pay.md",
                                 "marketing/landing/for/build.py", "marketing/library/build.py"])
def test_no_claim_that_gabi_knows_what_was_paid(rel):
    """גבי רואה מסמך **פתוח** במערכת החשבוניות — לא יודע אם שולם בביט/בהעברה (ולכן יש את שער האישור).
    «מוצא חשבוניות שלא שולמו» הבטיח יותר ממה שיש ⇒ «מוצא את החשבוניות הפתוחות», ובעל העסק מסמן מה שולם."""
    t = (ROOT / rel).read_text(encoding="utf-8")
    bad = [u for u in UNPAID if u in t]
    assert not bad, f"{rel}: {bad}"


# 8.12 (ראש הצוות): אותה טעות במשמעות גם במסמכי הצוות — team/market.md אמר שה«נודניק» של iCount «מאתר מסמכים
# שלא שולמו» ושבלי רשימה «גבי לא יכול למצוא חשבוניות שלא שולמו». מערכת (גבי או מתחרה) רואה מסמך **פתוח**, לא
# יודעת מה שולם. נועל את כל team/ ו-sales/: מערכת כנושא + «שלא שולמו / מה לא שולם / מי לא שילם».
# (critic.md שטוען «פתוח ≠ לא שולם», והודעות לקוח כמו «עוד לא שולם», לא נתפסים — אין בהם מערכת כנושא.)
SYSTEM_KNOWS_UNPAID = re.compile(
    r"(?:גבי|המערכת|הכלי|מאתר|מזהה|מוצא|למצוא|לזהות|לאתר)[^.|\n]{0,30}"
    r"(?:שלא שולמו|מה לא שולם|מי לא שילם|שלא שולם)")


@pytest.mark.parametrize("p", sorted([*(ROOT / "team").glob("*.md"), *(ROOT / "sales").glob("*.md")]),
                         ids=lambda p: p.relative_to(ROOT).as_posix())
def test_team_docs_do_not_say_a_system_knows_what_was_unpaid(p):
    rel = p.relative_to(ROOT).as_posix()
    # ציטוט «…» של הניסוח הישן (יומן תיקון: «מוצא חשבוניות שלא שולמו» ⇒ …) אינו טענה ⇒ מוסר לפני החיפוש
    text = re.sub(r"«[^»\n]*»", "«»", p.read_text(encoding="utf-8"))
    hits = [m.group(0) for m in SYSTEM_KNOWS_UNPAID.finditer(text)]
    assert not hits, f"{rel}: {hits}"
