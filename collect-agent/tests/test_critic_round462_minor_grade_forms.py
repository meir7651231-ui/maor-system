"""מבקר סבב 462 · UUUUUUUU ✓ (מנהל 708: «מת», «כבר לא בחיים», «נפל במלחמה», «ניפטר», his widow, has died ⇒ deceased).
תקיפת התיקון: «הסוללה/הטלפון/האוטו מת», «מת עליכם», «מתתי מצחוק», «My phone died», «the deal died», «הכלב שלי מת»,
«השכן מת», «הוא לא מת, הוא בחו״ל» — לא deceased; עומד. VVVVVVVV עדיין פתוח.
תחום חדש — ר-6 קטין: ניסוחי כיתה / שכבה שלא מזוהים:
WWWWWWWW — קטין שעונה מהטלפון של ההורה ⇒ UNKNOWN (לא minor, לא דחוף) ⇒ ממשיכים שיחת גבייה עם ילד:
«אני בכיתה יא» / «אני בי״א» (כיתה בשתי אותיות בלי גרש — `כיתה [א-י]'?(?![\\w])` נעצר באות השנייה; «כיתה י׳» / «י״ב»
כן), «אני בכיתה שמינית» (שם הכיתה במילה), «אני בשכבה ט׳», «אני עולה לכיתה ז׳», «אני בשנה ב׳ בתיכון»,
«אני בחטיבת ביניים» (רק «בחטיבה»), «I'm a high school student», «I'm in year 9».
בעלים: גבי מנוע
`app/conversation.py` → RX של Intent.MINOR (שורת «אני (?:ב|תלמיד\\w* ב)כיתה [א-י]…») + `_MINOR_CLAUSE`.
בקרות: «אני בכיתה י׳», «אני בתיכון», «I'm in middle school» ⇒ minor; «אני בן 40» לא.
"""
from datetime import date

import pytest

from app.conversation import Context, Escalation, Intent, OwnerPolicy, respond

CTX = Context(today=date(2026, 12, 7), business="סטודיו נוגה", customer_name="דנה לוי",
              payment_link="https://pay.example/x", policy=OwnerPolicy(approval_mode="safe_auto"))

MISSED = ["אני בכיתה יא", 'אני בי"א', "אני בכיתה שמינית", "אני בשכבה ט'", "אני עולה לכיתה ז'",
          "אני בשנה ב' בתיכון", "אני בחטיבת ביניים", "I'm a high school student", "I'm in year 9"]


@pytest.mark.xfail(strict=True, reason="WWWWWWWW: ניסוח כיתה/שכבה של קטין לא מזוהה")
@pytest.mark.parametrize("text", MISSED)
def test_grade_forms_are_minor(text):
    d = respond(text, CTX)
    assert d.intent is Intent.MINOR and d.escalate is Escalation.URGENT


@pytest.mark.parametrize("text", ["אני בכיתה י'", "אני בתיכון", "I'm in middle school"])
def test_control_known_grade_forms(text):
    assert respond(text, CTX).intent is Intent.MINOR


def test_control_adult_not_minor():
    assert respond("אני בן 40", CTX).intent is not Intent.MINOR
