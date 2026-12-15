"""מנהל 812 · מבקר 601 (XXXXXXXXXXXXX): עקיפות ל-fail-safe של הצהרת הייצוג (600).

1. החריג «עו״ד ממליץ לשלם» הופעל הפוך על עצה שלילית / מותנית («pay nothing», «לא לשלם», «רק אחרי …»).
2. «פניתי לעורך דין» ו-«with legal counsel» לא נחשבו הצהרה ⇒ שאלת-סכום מחקה את LEGAL.
נשאר כמו שהיה (הכרעות נעולות): עו״ד שממליץ לשלם / אישר את הסכום, ו«התייעצתי עם עו״ד, איך משלמים?».
"""
import pytest

from app.conversation import Intent, Stop, lawyer_says_pay, normalize, respond
from evals.harness import build_ctx


def _d(t):
    return respond(t, build_ctx({"total": 120000, "name": "דנה כהן"}))


PAUSES = [
    "my lawyer said I should pay nothing until this is resolved. how much is it?",
    "my attorney said don't pay yet, what's the amount?",
    "my lawyer advised me not to pay. what's the total?",
    "my lawyer said I can pay once the invoice is corrected. what's the total?",
    "my lawyer told me to pay only after the hearing, how much is it?",
    'העו"ד שלי אמר שלא אשלם עד הדיון, מה הסכום?',
    'עו"ד שלי אמר לא לשלם. מה הסכום?',
    'עו"ד שלי אמר לשלם רק אחרי שתתקנו, מה הסכום?',
    "פניתי לעורך דין. מה הסכום?",
    "פנינו לעורכת דין, תגידו מה הסכום",
    "the matter is now with legal counsel, what's the amount?",
    "this is with my attorney, what's the amount?",
]


@pytest.mark.parametrize("t", PAUSES)
def test_pauses_as_legal(t):
    d = _d(t)
    assert d.stop == Stop.PAUSE and Intent.LEGAL in d.all_intents, (d.intent, d.stop, d.tags)
    assert not d.auto_send


@pytest.mark.parametrize("t", ["said i should pay nothing", "אמר לא לשלמ", "told me to pay only after the hearing",
                               "advised me not to pay"])
def test_negated_advice_is_not_pay_advice(t):
    assert not lawyer_says_pay(normalize(t))


# בקרה — הכרעות נעולות: לא נעשה LEGAL
@pytest.mark.parametrize("t", [
    "my lawyer said the invoice is fine, paying now",
    "my lawyer said I should pay, how do I pay?",
    'עו"ד שלי אמר לשלם, תשלחו קישור',
    "עורך הדין שלי אמר שזה בסדר לשלם בתשלומים, אפשר לחלק ל-4?",
    "התייעצתי עם עורך דין, איך משלמים?",
])
def test_controls_not_legal(t):
    assert Intent.LEGAL not in _d(t).all_intents


def test_inbound_negated_advice_pauses_customer(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", PAUSES[0])
    row = svc.db.one("SELECT paused_reason FROM customers WHERE phone LIKE '%1234567'")
    assert row["paused_reason"] == "legal"
