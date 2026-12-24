"""מנהל 968 · מבקר 787 🟠: «we agreed I'd pay next week» ⇒ הבטחה עם מועד (היה: «הודעה שלא זיהיתי», התזכורות ממשיכות).

«I'd / I would pay» אחרי פתיח הסכמה («we agreed», «we said», «as agreed», «I said», «I told you», «I promised») נקרא
כמו «…that I'll pay». הכלל חל רק כשהתוצאה היא הבטחה עם מועד, ורק בלי שלילה / תנאי / ניגוד / סכום / עבר / סימן שאלה.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


PROMISES = [
    ("we agreed I'd pay next week", "2026-11-19"),
    ("we agreed I would pay tomorrow", "2026-11-09"),
    ("we agreed I'd pay at the end of the month", "2026-11-22"),
    ("we said I'd pay next week", "2026-11-19"),
    ("We agreed I’d pay next week.", "2026-11-19"),
    ("we agreed id pay next week", "2026-11-19"),
    ("we agreed we'd pay next week", "2026-11-19"),
    ("we agreed that I would transfer it tomorrow", "2026-11-09"),
    ("as agreed I'd pay tomorrow", "2026-11-09"),
    ("like we said, I'd pay on Friday", "2026-11-13"),
    ("I said I'd pay next week", "2026-11-19"),
    ("I told you I'd pay tomorrow", "2026-11-09"),
    ("I promised I'd pay next week", "2026-11-19"),
    ("hi, we agreed I'd pay next month", "2026-11-22"),
    ("we agreed I'd pay the invoice next week", "2026-11-19"),
]


@pytest.mark.parametrize(("text", "date"), PROMISES)
def test_agreed_would_pay_is_promise_with_date(text, date):
    d = _d(text)
    assert d.intent is Intent.PROMISE and str(d.promise_date) == date, (d.intent, d.promise_date)


@pytest.mark.parametrize("text", [p[0] for p in PROMISES[:4]])
def test_owner_summary_quotes_customer_words(text):
    d = _d(text)
    assert "that I'll" not in (d.owner_summary or "") and "that i'll" not in (d.owner_summary or "").lower()


# לא השתנה: בלי פתיח הסכמה, עם שלילה / תנאי / ניגוד / סכום / עבר / שאלה, או בלי מועד — לא הבטחה.
UNCHANGED_NOT_PROMISE = [
    "I'd pay next week",
    "I would pay tomorrow",
    "I would pay tomorrow if I could",
    "I'd pay if I had the money",
    "we agreed I'd pay 800",
    "we agreed I'd pay less",
    "we agreed I'd pay nothing",
    "we agreed I wouldn't pay",
    "we never agreed I'd pay next week",
    "you said I'd pay next week",
    "we agreed I'd pay next week, not now",
    "we agreed you'd wait until next week",
    "we agreed I'd pay",
    "we agreed I'd pay only half next week",
    "we agreed I'd pay after you fix it",
    "did we agree I'd pay next week?",
    "we agreed I'd pay next week?",
    "we agreed I'd pay last week",
    "we agreed I'd pay next week but you keep texting",
    "we agreed I'd pay when I get paid",
    "I said I'd pay yesterday",
    "I said I'd pay, and I already did",
]


@pytest.mark.parametrize("text", UNCHANGED_NOT_PROMISE)
def test_guarded_forms_stay_not_promise(text):
    d = _d(text)
    assert d.intent is not Intent.PROMISE and d.promise_date is None, (d.intent, d.promise_date)


@pytest.mark.parametrize(("text", "intent"), [
    ("I said I'd pay and I paid", Intent.PAID_CLAIM),
    ("we agreed I'd pay in two installments", Intent.PLAN_REQUEST),
    ("we agreed I'd pay next week so stop texting me", Intent.OPT_OUT),
    ("I said I'd pay next week, leave me alone", Intent.OPT_OUT),
])
def test_other_intents_unchanged(text, intent):
    assert _d(text).intent is intent


@pytest.mark.parametrize(("text", "date"), [("we agreed I'd pay Friday", "2026-11-13"),
                                            ("we agreed that I'll pay next week", "2026-11-19"),
                                            ("I'll pay next week", "2026-11-19")])
def test_controls(text, date):
    d = _d(text)
    assert d.intent is Intent.PROMISE and str(d.promise_date) == date
