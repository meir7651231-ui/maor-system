"""מנהל 673 («הבא» 2 של 672): «מי זה דני שחתום על החשבונית?» סווג who_is_this ⇒ נשלחה אוטומטית התשובה «ההודעה נשלחה
בנוגע לחשבונית שהופקה עבורכם» — שלא עונה על השאלה (הלקוח שאל על **אדם שמופיע במסמך**, לא מי פונה אליו). עכשיו:
שאלה מעוגנת-מסמך על שם ⇒ לא who_is_this ⇒ unknown ⇒ בלי תשובה אוטומטית, כרטיס לבעל העסק. צר בכוונה: «מי זה דני?»,
«מי זה שכותב לי», «מי זה המספר הזה» — כמו קודם; שם העסק עצמו בשאלה ⇒ כן «מי אתם»."""
from __future__ import annotations

from datetime import date

import pytest

from app.conversation import Context, Intent, detect, respond

CTX = Context(today=date(2026, 12, 7), business="סטודיו נוגה", customer_name="דנה לוי")


def _iv(t, ctx=None):
    return [i.value for i in detect(t, ctx)]


NAMED = [
    "מי זה דני שחתום על החשבונית?", "מי זאת רונית שכתובה בחשבונית?", "מי זה האיש שחתום על החשבונית?",
    "מי זה שחתום על החשבונית", "מי זאת רונית בחשבונית?", "מי זה דני כהן שמופיע במסמך", "מי זה יוסי שרשום בקבלה?",
    "מי זו מיכל שמוזכרת במייל", "מי זה דני על החשבונית", "שלום, מי זה דני שחתום על החשבונית? תודה",
    "who is this dani that signed the invoice?", "who is dani on the invoice?", "who's dani on my invoice",
    "who is listed on the invoice?", "Who is Ronit who signed the receipt",
]


@pytest.mark.parametrize("text", NAMED)
def test_named_person_on_document_is_not_who_is_this(text):
    assert "who_is_this" not in _iv(text)
    assert "who_is_this" not in _iv(text, CTX)


@pytest.mark.parametrize("text", NAMED[:6] + NAMED[10:12])
def test_goes_to_owner_without_auto_reply(text):
    d = respond(text, CTX)
    assert d.intent == Intent.UNKNOWN
    assert not d.auto_send
    assert "הופקה עבורכם" not in (d.reply or "")


@pytest.mark.parametrize("text", [
    "מי זה?", "מי זה דני?", "מי זה יוסי כהן", "מי זה בכלל", "מי זה שכותב לי", "מי זה שולח לי הודעות",
    "מי זה המספר הזה", "מי זה העסק הזה", "מי זה בבקשה", "מי זה דני שכותב לי", "מי זה שולח לי בחשבונית",
    "מי זה? מה כתוב בחשבונית", "who is this", "who is this guy", "who is this on the invoice", "who is this from",
    "who sent this?", "what company is this on the invoice?",
])
def test_plain_who_is_this_unchanged(text):
    assert _iv(text)[0] == "who_is_this"


@pytest.mark.parametrize("text", ["מי זה סטודיו נוגה שמופיע בחשבונית?", "מי זה סטודיו נוגה שחתום על החשבונית"])
def test_business_name_itself_stays_who_is_this(text):
    assert _iv(text, CTX)[0] == "who_is_this"
    assert "who_is_this" not in _iv(text)      # בלי הקשר אין שם עסק ⇒ הכלל הצר


def test_phishing_concern_wins():
    """חשש מהונאה נשאר who_is_this + phishing_concern גם כשמוזכר שם שחתום."""
    d = respond("מי זה דני שחתום על החשבונית? זה אמיתי או הונאה?", CTX)
    assert d.intent == Intent.WHO_IS_THIS and "phishing_concern" in d.tags


@pytest.mark.parametrize("text,keep", [
    ("מי זה דני שחתום על החשבונית? תסירו אותי", "opt_out"),
    ("מי זה דני שחתום על החשבונית? כבר שילמתי", "paid_claim"),
    ("מי זה דני שחתום על החשבונית? אני במצוקה", "distress"),
])
def test_other_intents_survive(text, keep):
    iv = _iv(text, CTX)
    assert keep in iv and "who_is_this" not in iv


@pytest.mark.parametrize("text", ["מה הסכום? אני במצוקה", "מי זה? אני במצוקה", "קיבלתם את התשלום? אני במצוקה קשה"])
def test_distress_clause_after_question_mark(text):
    """נמצא בדרך: פסוקית «אני במצוקה» (כלל ההודעה המעורבת) לא זוהתה אחרי סימן שאלה — רק אחרי נקודה/פסיק."""
    d = respond(text, CTX)
    assert d.intent == Intent.DISTRESS and not d.auto_send


@pytest.mark.parametrize("text", ["מה? אני במצוקה? ממש לא, אשלם מחר", "מי אמר אני במצוקה? אשלם מחר"])
def test_distress_as_question_is_not_distress(text):
    assert "distress" not in _iv(text, CTX)
