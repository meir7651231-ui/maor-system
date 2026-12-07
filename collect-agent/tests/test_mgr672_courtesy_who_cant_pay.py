"""מנהל 672 — «מעטפת נימוס» גם ל-who_is_this / cant_pay המעוגנות («הבא» 1 של 671 / «הבא» 2 של 670).

לפני התיקון 49 מ-306 תאים איבדו את הכוונה:
  • «שלום, מה זה» / «סליחה, מה זה?» / «מה זה בבקשה?» / «קיבלתי את ההודעה שלכם. מה זה. יום טוב» ⇒ unknown
  • «מה זה, תודה» / «who dis, thanks» ⇒ thanks (הלקוח שאל מי פונה אליו וקיבל «בשמחה»)
  • «sorry, who is this» / «hello good morning who are you» / «hi, who sent this» ⇒ unknown
  • «שלום, על מה זה» ⇒ copy_request בלבד (בלי who_is_this שיש להודעה החשופה)
  • «hi, no money rn» / «קשה לי בבקשה» ⇒ unknown (קושי בתשלום בלי השהיה ובלי כרטיס)
התיקון: `_courtesy_core_wide` — קילוף רשימה סגורה מהקצוות (ברכות/התנצלות + משפט-פתיחה + סיומות נימוס) ובדיקה חוזרת
של WHO_IS_THIS / CANT_PAY על הליבה. הבדיקה לפי **ההשלכה**: כוונה ראשית, עצירה והסלמה זהות להודעה החשופה.
"""
from __future__ import annotations

from datetime import date

import pytest

from app.conversation import (
    Context,
    Intent,
    OpenInvoice,
    _courtesy_core_wide,
    detect,
    normalize,
    respond,
)

CTX = Context(today=date(2026, 11, 8), business="סטודיו", customer_name="דנה כהן",
              invoices=(OpenInvoice("1001", 120000, due=date(2026, 10, 1)),), payment_link="https://pay.example/x")
IT = Intent
BASES: dict[Intent, list[str]] = {
    IT.WHO_IS_THIS: ["מי זה", "מי זה?", "מי אתם", "מה זה", "מה זה?", "על מה מדובר", "על מה זה",
                     "מאיפה יש לכם את המספר", "מה זאת ההודעה הזאת", "מי שולח", "ממי ההודעה", "איזה עסק זה",
                     "who is this", "who dis", "who's this", "who sent this", "what company is this", "who are you"],
    IT.CANT_PAY: ["אין לי כסף", "אני לא יכולה לשלם", "קשה לי עכשיו", "קשה לי", "אני במילואים", "פוטרתי",
                  "אני במצוקה כלכלית", "אני בשבעה", "תקופה קשה", "i have no money", "no money rn", "i can't pay",
                  "i can't afford it", "i lost my job", "i'm broke", "i ain't got money"],
}


def _he(s: str) -> bool:
    return any("א" <= c <= "ת" for c in s)


def _variants(b: str):
    he, q = _he(b), "?" if b.endswith("?") else ""
    yield "lead", ("שלום, " if he else "hi, ") + b
    yield "lead2", ("היי בוקר טוב " if he else "hello good morning ") + b
    yield "sorry", ("סליחה, " if he else "sorry, ") + b
    yield "tail", b.rstrip("?") + (" בבקשה" if he else " please") + q
    yield "tail_thanks", b + (", תודה" if he else ", thanks")
    yield "intens", b + "!!!"
    head, tail = ("קיבלתי את ההודעה שלכם. ", ". יום טוב") if he else ("got your message. ", ". have a good day")
    yield "mid", head + b + tail
    yield "greet_mid", ("שלום, " if he else "hi, ") + head + b + tail
    yield "case_or_dot", b + "." if he else b.upper()


MATRIX = [pytest.param(it, b, t, id=f"{it.value}-{name}-{n}")
          for it, bases in BASES.items() for n, b in enumerate(bases) for name, t in _variants(b)]


@pytest.mark.parametrize("intent,base,text", MATRIX)
def test_same_consequence_as_bare_in_every_position(intent, base, text):
    bare, d = respond(base, CTX), respond(text, CTX)
    assert intent in bare.all_intents, base
    assert intent in d.all_intents, (text, d.intent.value, [x.value for x in d.secondary])
    assert (d.intent, d.stop, d.escalate) == (bare.intent, bare.stop, bare.escalate), \
        (text, d.intent.value, d.stop.value, d.escalate.value, "bare:", bare.intent.value, bare.stop.value)


def test_matrix_size():
    assert len(MATRIX) == 306


# «תודה» בסוף לא הופכת שאלה ל«תודה»
@pytest.mark.parametrize("text", ["מה זה, תודה", "who dis, thanks", "מה זאת ההודעה הזאת, תודה"])
def test_question_beats_thanks(text):
    assert respond(text, CTX).intent == IT.WHO_IS_THIS


# ---------- שלילי: רשימה סגורה מהקצוות — לא מרחיב זיהוי ----------
WIDE = {IT.WHO_IS_THIS, IT.CANT_PAY}
NEGATIVE = [
    "שלום", "היי, תודה", "סליחה", "hi", "sorry, thanks", "שלום, קיבלתי את ההודעה, תודה",
    "שלום, מה זה הסכום הזה?",                 # שאלה על הסכום, לא «מי זה»
    "סליחה, מה זה אומר שיש לי יתרה?",
    "hi, is someone paying for this?",
    "שלום, איך משלמים? תודה", "היי, שילמתי כבר", "סליחה, אשלם מחר", "hi, how do i pay please",
    "שלום, לא קשה לי לשלם, אשלם היום",
    "sorry, i have money now, paying today",
]


@pytest.mark.parametrize("text", NEGATIVE)
def test_wide_strip_does_not_overmatch(text):
    got = set(detect(text)) & WIDE
    assert not got, (text, [i.value for i in got])


# «לא קשה לי» — שלילה מפורשת איננה קושי בתשלום (נמצא בדרך; היה cant_pay + השהיה גם בלי ברכה)
@pytest.mark.parametrize("text", ["לא קשה לי לשלם, אשלם היום", "זה לא קשה לי", "שלום, לא קשה לי עכשיו"])
def test_negated_hard_is_not_cant_pay(text):
    assert IT.CANT_PAY not in detect(text)


@pytest.mark.parametrize("text", ["קשה לי לשלם", "ממש קשה לי עכשיו", "לא, קשה לי החודש"])
def test_hard_still_cant_pay(text):
    assert IT.CANT_PAY in detect(text)


# הכוונות המגינות מנצחות כמו קודם — הקילוף הרחב רק מוסיף who_is_this / cant_pay
@pytest.mark.parametrize("text,primary", [
    ("שלום, מי זה? טעות במספר", IT.WRONG_PERSON),
    ("סליחה, מה זה? הסר", IT.OPT_OUT),
    ("היי, קשה לי. אני רוצה למות", IT.DISTRESS),
])
def test_protective_still_primary(text, primary):
    assert respond(text, CTX).intent == primary


@pytest.mark.parametrize("text,core", [
    ("שלום, מה זה", "מה זה"),
    ("היי בוקר טוב מה זה?", "מה זה?"),
    ("שלום, קיבלתי את ההודעה שלכם. מי זה. יום טוב", "מי זה"),
    ("sorry, who is this please", "who is this"),
    ("מה זה", "מה זה"),                          # אין מעטפת ⇒ אותו טקסט
    ("שלום", "שלום"),                            # הכול נימוס ⇒ לא מרוקנים
    ("שלומית שאלה מה זה", "שלומית שאלה מה זה"),   # «שלומ» בתחילת מילה אחרת לא מקולף
    ("היינו שם, מה זה", "היינו שם, מה זה"),
])
def test_courtesy_core_wide(text, core):
    assert _courtesy_core_wide(normalize(text)) == normalize(core)
