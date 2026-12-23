"""מנהל 946 · מבקר 768 (IIIIIIIIIIIIIIIIIIII 🟠): בקשת דחייה בלי מועד בצורת שאלה אינה «איך משלמים».

לפני: «can I pay later?» ⇒ HOW_TO_PAY — הלקוח/ה ביקש/ה זמן, קיבל/ה קישור תשלום, והתזכורות המשיכו.
«may I pay later?» / «אפשר לשלם אחר כך?» ⇒ UNKNOWN (כרטיס, בלי תשובה).
אחרי: כמו «I'll pay later» / «אשלם אחר כך» — PROMISE בלי תאריך, השהיה, ותשובה ששואלת «עד איזה תאריך בערך».
"""
import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx

LATER_EN = [
    "can I pay later?", "can I pay you later?", "Can I pay it later", "could I pay later?", "may I pay later?",
    "can we pay later?", "can I pay a bit later?", "can I pay a little later?", "can I pay you later on?",
    "can I pay late?", "can I pay another time?", "can I please pay later?", "can I settle it later?",
    "is it ok if I pay later?", "is it okay if we pay a little later?", "would it be ok to pay later?",
    "hi, can I pay later? thanks",
]
LATER_HE = [
    "אפשר לשלם אחר כך?", "אפשר לשלם מאוחר יותר?", "אפשר לשלם יותר מאוחר?", "אפשר לשלם קצת יותר מאוחר?",
    "אפשר לשלם את זה בהמשך?", "אוכל לשלם אחר כך?", "אני יכולה לשלם אחר כך?", "ניתן לשלם מאוחר יותר?",
]
# שאלת אמצעי / בקשת קישור מפורשת — נשארת «איך משלמים» עם קישור
STILL_LINK = [
    "how do I pay?", "can I pay?", "can I pay now?", "can I pay by card?", "can I pay online?",
    "can I pay later by card?", "can I pay later? how do I pay?", "can I pay later, send me the link",
]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", LATER_EN + LATER_HE)
def test_pay_later_question_is_dateless_promise(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE, (d.intent, d.reply)
    assert d.stop is Stop.PAUSE
    assert "https://" not in (d.reply or "")
    assert "עד איזה תאריך" in (d.reply or ""), d.reply


@pytest.mark.parametrize("text", LATER_EN + LATER_HE)
def test_same_card_as_statement_form(text):
    """אותה תוצאה כמו הצורה שכבר עבדה («I'll pay later»)."""
    ref, d = _d("I'll pay later"), _d(text)
    assert (d.intent, d.stop, d.escalate) == (ref.intent, ref.stop, ref.escalate)


@pytest.mark.parametrize("text", STILL_LINK)
def test_means_question_still_gets_link(text):
    d = _d(text)
    assert d.intent is Intent.HOW_TO_PAY and "https://" in (d.reply or ""), (d.intent, d.reply)


@pytest.mark.parametrize("text,intent", [
    ("can I pay tomorrow?", Intent.PROMISE),
    ("can I pay next week?", Intent.PROMISE),
    ("אפשר לשלם מחר?", Intent.PROMISE),
    ("can I pay in installments?", Intent.PLAN_REQUEST),
    ("can't pay later", Intent.CANT_PAY),
    ("can you send it later?", Intent.UNKNOWN),
    ("אפשר לשלם?", Intent.UNKNOWN),
])
def test_neighbours_unchanged(text, intent):
    assert _d(text).intent is intent


def test_later_today_keeps_today_date():
    d = _d("can I pay later today?")
    assert d.intent is Intent.PROMISE and "8.11" in (d.reply or ""), d.reply


def test_dated_later_keeps_explicit_date():
    d = _d("can I pay no later than friday?")
    assert d.intent is Intent.PROMISE and "13.11" in (d.reply or ""), d.reply
