"""מנהל 969 · שארית 968 (ה) 🟠 + מבקר 788 (החלק האנגלי).

(א) «we never agreed that I'll pay next week», «I never said I'll pay next week», «did we agree that I'll pay next
    week?», «who said I'll pay tomorrow?» נרשמו כהבטחה עם מועד — הפוך ממה שהלקוח אמר (התזכורות הושהו, בעל העסק ראה
    «הבטיח/ה לשלם»). עכשיו: לא הבטחה (נקרא כמו «… I'd pay …»).
(ב) «I'll pay end of week» / «I'll pay EOW» (בלי the / by) ⇒ היה הבטחה בלי מועד; עכשיו השבת הקרובה (14.11), כמו
    «by the end of the week» (מנהל 967).
היום בבדיקות: 8.11.2026 (יום ראשון).
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


DENIED = [
    "we never agreed that I'll pay next week",
    "We never agreed that I’ll pay next week.",
    "we didn't agree that I'll pay next week",
    "we did not agree that we'll pay next week",
    "I never said that I'll pay next week",
    "I never said I'll pay next week",
    "I didn't say I'll pay next week",
    "I never promised I'll pay tomorrow",
    "I never told you I'll pay tomorrow",
    "nobody agreed that I'll pay tomorrow",
    "no one said I'll pay tomorrow",
    "who said that I'll pay next week",
    "who said I'll pay next week?",
    "did we agree that I'll pay next week?",
    "did I say I'll pay tomorrow?",
    "when did I say I'll pay tomorrow?",
    "we never agreed I'm going to pay tomorrow",
    "we never agreed that I will transfer it next week",
    "hi, we never agreed that I'll pay next week",
    "sorry but I never said I'll pay next week",
]


@pytest.mark.parametrize("text", DENIED)
def test_denied_agreement_is_not_a_promise(text):
    d = _d(text)
    assert d.intent is not Intent.PROMISE, (d.intent, d.promise_date)
    assert d.promise_date is None
    assert Intent.PROMISE not in d.secondary


def test_owner_sees_the_customers_own_words():
    text = "we never agreed that I'll pay next week"
    d = _d(text)
    assert "I'd pay" not in (d.owner_summary or "")


@pytest.mark.parametrize(("text", "date"), [
    # הבטחה אמיתית עם מועד משלה אחרי ההכחשה ⇒ המועד האמיתי, לא המועד שהוכחש
    ("we never agreed that I'll pay next week, but I'll pay tomorrow", "2026-11-09"),
    ("I never said I'll pay next week, I said I'll pay tomorrow", "2026-11-09"),
    # בלי הכחשה — כמו קודם
    ("we agreed that I'll pay next week", "2026-11-19"),
    ("I said I'll pay next week", "2026-11-19"),
    ("we agreed I'd pay next week", "2026-11-19"),
    ("I'll pay next week", "2026-11-19"),
    # ההכחשה לא צמודה ל«I'll pay» ⇒ כמו קודם
    ("we never agreed on that, I'll pay next week", "2026-11-19"),
    ("I never said no, I'll pay tomorrow", "2026-11-09"),
])
def test_real_promises_unchanged(text, date):
    d = _d(text)
    assert d.intent is Intent.PROMISE and str(d.promise_date) == date, (d.intent, d.promise_date)


@pytest.mark.parametrize(("text", "intent"), [
    ("we never agreed that I'll pay next week, I already paid", Intent.PAID_CLAIM),
    ("we never agreed that I'll pay next week, stop texting me", Intent.OPT_OUT),
    ("we never agreed that I'll pay 500, I don't owe that", Intent.DISPUTE),
    ("we never agreed to that", Intent.DISPUTE),
    ("I won't pay next week", Intent.DISPUTE),
])
def test_other_intents_unchanged(text, intent):
    assert _d(text).intent is intent


@pytest.mark.parametrize("text", ["I'll pay end of week", "will pay end of week", "I'll pay EOW", "I'll pay eow",
                                  "I'll pay end of week, ok?", "ok I'll pay end of week thanks"])
def test_end_of_week_without_article_is_this_saturday(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and str(d.promise_date) == "2026-11-14", (d.intent, d.promise_date)


@pytest.mark.parametrize(("text", "date"), [
    ("I'll pay by the end of the week", "2026-11-14"),
    ("I'll pay end of next week", "2026-11-19"),
    ("I'll pay end of month", "2026-11-22"),
    ("I'll pay end of week after next", None),      # לא «השבוע הזה» ⇒ נשאר בלי מועד
    ("אשלם בסוף השבוע", None),                       # עברית: נעול במכוון (מנוע 712 / מבקר 788 פתוח)
])
def test_end_of_week_neighbours_unchanged(text, date):
    d = _d(text)
    assert d.intent is Intent.PROMISE
    assert (str(d.promise_date) if d.promise_date else None) == date


def test_bare_end_of_week_is_not_a_promise():
    assert _d("end of week").intent is not Intent.PROMISE
