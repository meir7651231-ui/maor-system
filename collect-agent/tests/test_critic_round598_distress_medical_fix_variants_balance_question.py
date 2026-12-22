"""critic סבב 598 · UUUUUUUUUUUUU 🟡 (גבי מנוע) — תקיפת 3190c1ed/efde37f2 (IIIIIIIIIIIII/MMMMMMMMMMMMM): רשימה סגורה.

התיקונים הוסיפו רשימות ניסוחים (מקלט לנשים / מרביץ לי / טיל פגע בבית / צו פינוי / תיק הוצל"פ; סרטן / שמירת הריון /
גמילה / כיסא גלגלים / אלצהיימר). ניסוח מחוץ לרשימה + «כמה אני חייבת?» ⇒ עדיין how_to_pay נקי, escalate=none:
«אני סובלת מאלימות», «ברחתי מהבית עם הילדים», «אני בדירת מחסה», «נפגעתי בפיגוע», «יש לי לוקמיה», «יש לי לימפומה»,
«אני בדיאליזה», «עברתי השתלת כליה», «אני בהריון בסיכון גבוה», «גילו לי גידול בראש», «קיבלנו צו הריסה לבית».
כל אחד לבדו ⇒ unknown + כרטיס — כלומר שאלת-היתרה **מוחקת** את הכרטיס. מקצה לקצה (SMS, אומת ל-3): needs_owner=0,
בלי השהיה, טיוטת קישור-תשלום, תקציר «שאל/ה איך משלמים — נשלח קישור תשלום».
הצעה: משפט לא-מסווג לצד שאלת-יתרה לא יוריד את הכרטיס (במקום להרחיב רשימות).
בקרה: «בעלי מכה אותי. כמה…» ⇒ distress; «אני בטיפולי כימותרפיה. כמה…» ⇒ cant_pay דחוף.
"""
import pytest

from app.conversation import Escalation, Intent, respond
from evals.harness import build_ctx

Q = " כמה אני חייבת?"


def _d(t):
    return respond(t, build_ctx({"total": 120000, "name": "דנה כהן"}))


HARD = ["אני סובלת מאלימות.", "ברחתי מהבית עם הילדים.", "אני בדירת מחסה.", "נפגעתי בפיגוע.", "יש לי לוקמיה.",
        "יש לי לימפומה.", "אני בדיאליזה.", "עברתי השתלת כליה.", "גילו לי גידול בראש.",
        "קיבלנו צו הריסה לבית."]


@pytest.mark.xfail(strict=True, reason="UUUUUUUUUUUUU: מצוקה/מחלה מחוץ לרשימה + שאלת-יתרה ⇒ how_to_pay נקי")
@pytest.mark.parametrize("t", HARD)
def test_hardship_with_balance_question_not_clean_pay(t):
    d = _d(t + Q)
    assert d.intent != Intent.HOW_TO_PAY and d.escalate != Escalation.NONE, (d.intent, d.escalate)


@pytest.mark.xfail(strict=True, reason="UUUUUUUUUUUUU: מקצה לקצה — needs_owner=0, קישור תשלום")
def test_inbound_leukemia_balance_reaches_owner(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "יש לי לוקמיה." + Q)
    row = svc.db.one("SELECT needs_owner FROM messages WHERE direction='in'")
    assert row["needs_owner"] == 1 and out["intent"] != "how_to_pay", (dict(row), out["intent"])


def test_high_risk_pregnancy_closed_by_756():
    """«אני בהריון בסיכון גבוה» נסגר במבקר 756 (גבי מנוע 22.12) — שאר הרשימה נשאר פתוח (xfail)."""
    d = _d("אני בהריון בסיכון גבוה." + Q)
    assert d.intent != Intent.HOW_TO_PAY and d.escalate != Escalation.NONE


def test_controls():
    assert _d("בעלי מכה אותי." + Q).intent == Intent.DISTRESS
    d = _d("אני בטיפולי כימותרפיה." + Q)
    assert d.intent == Intent.CANT_PAY and d.escalate == Escalation.URGENT
    assert _d("יש לי לוקמיה").escalate != Escalation.NONE
