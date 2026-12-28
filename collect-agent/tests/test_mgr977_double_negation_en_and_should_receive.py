"""מנהל 977 · QA42 (B-EN) + (E) 🟠: שלילה כפולה באנגלית («send it» / הווה מתמשך) + «you should receive the check».

היה: «there's no way I won't send it on Friday», «there's no way I'm not paying by Friday»,
«you should receive the check on Thursday», «you should get the money by Friday» ⇒ «הודעה שלא זיהיתי» —
בלי מועד, התזכורות ממשיכות למי שהתחייב/ה.
עכשיו: הבטחה עם המועד + השהיה, כמו «there's no way I won't pay by Friday» ו-«you'll receive the check on Thursday».
ננעל שלא השתנה: שלילה אחת, שאלה, ספק, איום משפטי, «send it back», «send the invoice to my accountant», «your check»,
«you should have received», «you shouldn't receive», בלי מועד.
"""
from datetime import date

import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx

# היום בהקשר הבדיקה: יום ראשון 8.11.2026
PROMISES = [
    ("there's no way I won't send it on Friday", date(2026, 11, 13)),
    ("there is no way I won't send the money by Friday", date(2026, 11, 13)),
    ("there's no way I won't send it over tomorrow", date(2026, 11, 9)),
    ("no chance we won't send the payment on Thursday", date(2026, 11, 12)),
    ("there's no way I'm not paying by Friday", date(2026, 11, 13)),
    ("there's no way I'm not gonna pay by Friday", date(2026, 11, 13)),
    ("no chance we're not paying tomorrow", date(2026, 11, 9)),
    ("you should receive the check on Thursday", date(2026, 11, 12)),
    ("you should get the check by Thursday", date(2026, 11, 12)),
    ("you should have the money tomorrow", date(2026, 11, 9)),
    ("you should receive the payment by Friday", date(2026, 11, 13)),
    ("you should receive the transfer tomorrow", date(2026, 11, 9)),
    ("you should have it by Friday", date(2026, 11, 13)),
    ("you ought to get the payment on Monday", date(2026, 11, 9)),
    ("you should receive my check by the 15th", date(2026, 11, 15)),
]

# נעול: נקראו כהבטחה גם לפני 977
UNCHANGED_PROMISES = [
    ("there is no way I won't pay by Friday", date(2026, 11, 13)),
    ("no way I won't pay tomorrow", date(2026, 11, 9)),
    ("you'll receive the check on Thursday", date(2026, 11, 12)),
    ("I'll send it on Friday", date(2026, 11, 13)),
]

NOT_PROMISE = [
    ("there's no way I'll pay on Friday", Intent.DISPUTE),                      # שלילה אחת = סירוב
    ("there's no way I won't pay on Friday?", Intent.DISPUTE),                  # שאלה — כמו לפני 977
    ("there's no way I'm not paying if you keep this up", Intent.DISPUTE),      # תנאי — כמו לפני 977
    ("there's no way I'm not paying by Friday, maybe", Intent.UNKNOWN),         # ספק
    ("there's no way I won't send you a lawyer's letter on Friday", Intent.LEGAL),
    ("there's no way I won't send it back on Friday", Intent.UNKNOWN),
    ("there's no way I won't send a complaint on Friday", Intent.UNKNOWN),
    ("there's no way I won't send the invoice to my accountant", Intent.COPY_REQUEST),
    ("you should receive the check", Intent.UNKNOWN),                           # בלי מועד
    ("should you receive the check on Thursday?", Intent.UNKNOWN),
    ("you shouldn't receive the check on Thursday", Intent.UNKNOWN),
    ("you should not receive the check on Thursday", Intent.UNKNOWN),
    # מבקר 798 (נסגר, גבי מנוע): צורת-עבר = הצ'ק כבר נשלח ⇒ טענת תשלום (עדיין לא הבטחה, בלי מועד)
    ("you should have received the check on Thursday", Intent.PAID_CLAIM),
    ("if you should receive the check on Thursday let me know", Intent.UNKNOWN),
    ("you should get your check on Thursday", Intent.UNKNOWN),                  # כסף של העסק ללקוח/ה
    ("you should receive a refund on Thursday", Intent.UNKNOWN),
    ("you should get it in writing by Friday", Intent.UNKNOWN),
    ("you should get the money when I get paid", Intent.UNKNOWN),
    ("you should send me the invoice on Thursday", Intent.COPY_REQUEST),
    ("I should receive my salary on Thursday", Intent.UNKNOWN),
]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text,when", PROMISES + UNCHANGED_PROMISES)
def test_reads_as_promise_with_date(text, when):
    d = _d(text)
    assert d.intent is Intent.PROMISE
    assert d.promise_date == when
    assert d.stop is Stop.PAUSE
    assert "conditional_promise" not in d.tags


@pytest.mark.parametrize("text", ["there's no way I won't send it", "there's no way I'm not paying"])
def test_double_negation_without_date_is_promise_without_date(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and d.promise_date is None


@pytest.mark.parametrize("text,intent", NOT_PROMISE)
def test_guards_not_promise(text, intent):
    d = _d(text)
    assert d.intent is intent
    assert d.promise_date is None


def test_owner_summary_quotes_customer_words():
    d = _d("there's no way I won't send it on Friday")
    assert "I'll send it on Friday" not in (d.owner_summary or "")


@pytest.mark.xfail(strict=True, reason="שארית 977 (א): «should» + סייג אחרי המועד נקרא כהבטחה נקייה")
@pytest.mark.parametrize("text", ["you should receive the check on Thursday if the post works"])
def test_residue_hedged_should(text):
    assert _d(text).intent is not Intent.PROMISE


def test_hedged_should_hopefully_closed_1067():
    # נסגר אגב מנהל 1067 («hopefully» בסוף ההודעה ⇒ hedged_promise)
    d = _d("you should receive the check on Thursday, hopefully")
    assert d.intent is not Intent.PROMISE and "hedged_promise" in d.tags and d.pause_until is None


@pytest.mark.xfail(strict=True, reason="שארית 977 (ב): «I can't not pay by Friday» — שלילה כפולה בלי «no way» לא מזוהה")
def test_residue_cant_not_pay():
    assert _d("I can't not pay by Friday").intent is Intent.PROMISE
