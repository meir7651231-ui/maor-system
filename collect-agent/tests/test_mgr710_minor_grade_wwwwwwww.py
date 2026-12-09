"""מנהל 710 · מבקר 462 🔴 WWWWWWWW (ר-6): קטין שמזדהה לפי כיתה / שכבה ⇒ minor + דחוף, לא UNKNOWN.

הבאג: «אני בכיתה יא» / «אני בי"א» (כיתה בשתי אותיות), «בכיתה שמינית», «בשכבה ט'», «עולה לכיתה ז'»,
«בשנה ב' בתיכון», «בחטיבת ביניים», «I'm a high school student», «I'm in year 9» ⇒ «לא ברור» ⇒ שיחת גבייה עם ילד.
התיקון צמוד לגוף ראשון; מורה, הורה שכותב על ילד, סטודנט/ית ו«year 2 of my degree» לא מתויגים.
"""
from datetime import date

import pytest

from app.conversation import Context, Escalation, Intent, OwnerPolicy, respond

CTX = Context(today=date(2026, 12, 7), business="סטודיו נוגה", customer_name="דנה לוי",
              payment_link="https://pay.example/x", policy=OwnerPolicy(approval_mode="safe_auto"))

MINOR = [
    "אני בי״ב", "אני בכיתה י״א, אמא תשלם", "אני רק בכיתה יב", "אני לומדת בשכבת י׳", "אני עולה לתיכון",
    "אני בט'", "אני תלמיד בכיתה יא", "אני ביסודי", "אני בכיתה ח", "אני בכיתה שתים עשרה",
    "עליתי לכיתה ח, זה הטלפון של אמא", "אני עדיין בחטיבת הביניים",
    "I am a middle schooler", "i'm in grade 7", "I'm a 9th grader", "im still in year 11",
    "I'm just a high-school kid",
]

NOT_MINOR = [
    "אני בן 40", "אני מלמדת בכיתה יא", "הבן שלי בכיתה יא, אשלם מחר", "הבת שלי עלתה לכיתה ח, אשלם מחר",
    "אני ביב", "אני בשנה ב' באוניברסיטה", "אני בשנה שנייה לתואר", "כשהייתי בכיתה יא שילמתי",
    "כשעליתי לכיתה ח עברנו דירה", "אני בכיתה של יוגה", "אני מורה בחטיבת ביניים",
    "אני בשכבה הראשונה של הבניין", "אני בחו\"ל", "אני בט\"ו בשבט חוזר", "אני בי-ם",
    "I'm a high school teacher", "I'm in year 2 of my degree", "I'm in year 3 of the plan",
    "I'm in grade A", "I'm in year 2026",
    "אני בשכבה ב' במילואים", "אני בי\"ד בחודש משלם", "I'm in grade 3 pay scale",
]


@pytest.mark.parametrize("text", MINOR)
def test_grade_forms_are_minor_and_urgent(text):
    d = respond(text, CTX)
    assert d.intent is Intent.MINOR and d.escalate is Escalation.URGENT


@pytest.mark.parametrize("text", NOT_MINOR)
def test_adults_and_third_person_are_not_minor(text):
    assert respond(text, CTX).intent is not Intent.MINOR


def test_minor_gets_no_payment_link():
    d = respond("אני בכיתה יא", CTX)
    assert "pay.example" not in (d.reply or "")
