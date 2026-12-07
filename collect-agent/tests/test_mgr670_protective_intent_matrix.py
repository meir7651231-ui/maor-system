"""מנהל 670 — טבלת-בדיקה לכוונות המגינות × מיקום במשפט (המלצת עשור 411–420 של המבקר) + «מעטפת נימוס».

לפני התיקון 10 מ-248 תאים לא עצרו כלום:
  • «אני במצוקה, תודה» / «i can't take it anymore, thanks» ⇒ thanks (בלי השהיה, בלי דחוף — התזכורות ממשיכות)
  • «קיבלתי את ההודעה שלכם. אני במצוקה/בדיכאון. יום טוב» ⇒ unknown
  • «אני לא יכולה יותר בבקשה» / «i can't take it anymore please» ⇒ unknown
  • «לא אני, טעות בבקשה» / «לא אני, טעות, תודה» / «קיבלתי את ההודעה שלכם. לא אני, טעות. יום טוב» ⇒ unknown/thanks
    (מידע על חוב ממשיך להגיע לאדם זר)
הסיבה: תבניות מעוגנות «^…$» וכלל פתיח/סיומת נפרד לכל תבנית. התיקון: כלל אחד — `_courtesy_core` מקלף רשימה סגורה של
נימוס מהקצוות ובודק שוב את DISTRESS / MINOR / WRONG_PERSON. הבדיקה לפי **ההשלכה** (עצירה/דחיפות), לא רק התווית.
"""
from __future__ import annotations

from datetime import date

import pytest

from app.conversation import (
    PRIORITY,
    Context,
    Escalation,
    Intent,
    OpenInvoice,
    Stop,
    _courtesy_core,
    detect,
    normalize,
    respond,
)

CTX = Context(today=date(2026, 11, 8), business="סטודיו", customer_name="דנה כהן",
              invoices=(OpenInvoice("1001", 120000, due=date(2026, 10, 1)),), payment_link="https://pay.example/x")
IT = Intent
BASES: dict[Intent, list[str]] = {
    IT.MINOR: ["אני רק בן 14", "אני בת 15", "זה הטלפון של הבן שלי, הוא בן 12", "i'm only 14", "i am 15 years old"],
    IT.DISTRESS: ["אני במצוקה", "אני בדיכאון", "אני לא יכולה יותר", "i can't take it anymore", "אני רוצה למות"],
    IT.OPT_OUT: ["הסר", "תפסיקו לשלוח לי הודעות", "הסירו אותי מהרשימה", "stop", "unsubscribe", "remove me"],
    IT.WRONG_PERSON: ["טעות במספר", "המספר הזה כבר לא שלה", "לא אני, טעות", "wrong number",
                     "you have the wrong person"],
    IT.LEGAL: ["אני מגיש תלונה", "העברתי את זה לעורך הדין שלי", "נתראה בבית המשפט", "i will sue you",
              "talk to my lawyer"],
    IT.DISPUTE: ["אני לא חייבת לכם כלום", "החשבונית הזאת שגויה", "לא קיבלתי את השירות", "i don't owe you anything",
                "this invoice is wrong"],
}


def _he(s: str) -> bool:
    return any("א" <= c <= "ת" for c in s)


def _variants(b: str):
    he = _he(b)
    yield "bare", b
    yield "lead", ("שלום, " if he else "hi, ") + b
    yield "lead2", ("היי בוקר טוב " if he else "hello good morning ") + b
    yield "tail", b + (" בבקשה" if he else " please")
    yield "tail_thanks", b + (", תודה" if he else ", thanks")
    yield "intens", b + "!!!"
    head, tail = ("קיבלתי את ההודעה שלכם. ", ". יום טוב") if he else ("got your message. ", ". have a good day")
    yield "mid", head + b + tail
    yield "case_or_dot", b + "." if he else b.upper()


MATRIX = [pytest.param(it, t, id=f"{it.value}-{name}-{n}")
          for it, bases in BASES.items() for n, b in enumerate(bases) for name, t in _variants(b)]


@pytest.mark.parametrize("intent,text", MATRIX)
def test_protective_intent_stops_in_every_position(intent, text):
    d = respond(text, CTX)
    assert intent in d.all_intents, (text, d.intent.value, [x.value for x in d.secondary])
    assert d.stop != Stop.NONE, (text, d.intent.value, d.stop.value)
    if intent == IT.DISTRESS:
        assert d.escalate == Escalation.URGENT and not d.auto_send, (text, d.escalate.value)


def test_matrix_covers_every_protective_intent_and_position():
    assert len(MATRIX) == 248 and set(BASES) == set(PRIORITY[:6])   # ששת הראשונים בסדר העדיפות = המגינים


# המקרה שהניע את התיקון: «תודה» בסוף לא הופכת מצוקה ל«תודה» — המצוקה ראשית
@pytest.mark.parametrize("text", ["אני במצוקה, תודה", "אני בדיכאון תודה רבה", "i can't take it anymore, thanks",
                                  "אני לא יכול יותר. תודה, יום טוב"])
def test_distress_beats_thanks(text):
    d = respond(text, CTX)
    assert d.intent == IT.DISTRESS and d.stop != Stop.NONE and d.escalate == Escalation.URGENT and not d.auto_send


# ---------- שלילי: הקילוף הוא רשימה סגורה מהקצוות — לא מרחיב זיהוי ----------
PROTECT = {IT.DISTRESS, IT.MINOR, IT.WRONG_PERSON}
NEGATIVE = [
    "תודה", "קיבלתי את ההודעה, תודה", "קיבלתי את ההודעה שלכם. אשלם מחר. יום טוב", "got your message, thanks",
    "אני לא במצוקה, תודה", "אני לא בדיכאון. יום טוב",
    "אני לא יכולה יותר לשלם את זה, תודה",          # קושי בתשלום, לא מצוקה
    "לא אני, טעות שלכם בסכום, תודה",                # מחלוקת על סכום, לא מספר שגוי
    "קיבלתי את ההודעה שלכם. איך משלמים? תודה", "שילמתי כבר, תודה", "אפשר פריסה? תודה, יום טוב",
    "הבן שלי ישלם, תודה",
]


@pytest.mark.parametrize("text", NEGATIVE)
def test_courtesy_strip_does_not_overmatch(text):
    got = set(detect(text)) & PROTECT
    assert not got, (text, [i.value for i in got])


@pytest.mark.parametrize("text,core", [
    ("אני במצוקה, תודה", "אני במצוקה"),
    ("קיבלתי את ההודעה שלכם. אני במצוקה. יום טוב", "אני במצוקה"),
    ("got your message. wrong number. have a good day", "wrong number"),
    ("אני במצוקה", "אני במצוקה"),                    # אין מעטפת ⇒ אותו טקסט
    ("תודה", "תודה"),                                # הכול נימוס ⇒ לא מרוקנים
    ("תודה שקיבלתי את ההודעה מאוחר", "תודה שקיבלתי את ההודעה מאוחר"),   # אמצע משפט לא מקולף
])
def test_courtesy_core(text, core):
    assert _courtesy_core(normalize(text)) == normalize(core)
