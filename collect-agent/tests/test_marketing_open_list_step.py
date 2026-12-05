"""צעד «אישור רשימת הפתוחות» מופיע בשיווק — ונעול לשער בקוד.

הפער: השער `open_review` דלוק כברירת מחדל במוצר (גבייה סוכן 15.11; מבקר סבב 1 #2: «פתוח בחשבונית ירוקה» ≠
«לא שולם» — ביט/העברה בלי סגירת מסמך). עד שבעל העסק עובר על הרשימה ומסמן «עדיין פתוחה» / «שולמה» לא נוצרת
אף תזכורת. השיווק תיאר «מחברים ⇒ כל בוקר רשימה ⇒ מאשרים» בלי הצעד הזה, ומייל הניסיון של יום 2 שלח את בעל
העסק ל«תור האישורים» — שבשלב הזה ריק. נועל: הצעד כתוב בדפי הנחיתה (שלב 1), במייל יום 2 (וה-CTA מוביל לרשימת
הפתוחות), בהודעת הפתיחה בבטא ובתשובה «מה אם הלקוח כבר שילם?»; והקוד עדיין עושה את זה (ברירת מחדל דלוקה,
אישור שמבחין בין פתוחה לשולמה, ובדיקות ההתנהגות של השער קיימות).
"""
import inspect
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
}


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
