"""מנהל 1101 · מבקר 902 (oooooooooooooooooooooooo 🟠): «not paying until you call me / send the invoice / link».

לפני התיקון: «🔴 חולק/ת על החוב» + דחוף — לקוח שמבקש שיחה / חשבונית / קישור סומן כחולק ושום דבר לא נשלח, אף ש-
«I will not pay until you call me» כבר נקרא כהבטחה מותנית (1092). הסיבה: רשימת הסירוב של 1092 דרשה נושא + won't.
עכשיו: אותה קריאה כמו הצורה התקנית. «…till you send the link» ⇒ בקשת קישור, גם בצורה התקנית («I won't pay till
you send the link» — הייתה מחלוקת כי 1092 דרש כוונה משנית). צר: דרישות אחרות / שאלה / תוספת ⇒ ללא שינוי.
"""
import pytest

from app.conversation import Escalation, Intent, respond
from evals.harness import build_ctx

CALL = ["not paying until you call me", "im not paying until you call me", "not gonna pay until you call me",
        "not paying unless you call me", "I'm not going to pay until you call me", "Not paying till you call me please"]
INVOICE = ["not paying until you send the invoice", "not paying till you send me the invoice",
           "im not paying until you send me the invoice", "not gonna pay till you send the invoice"]
LINK = ["not paying till you send the link", "I'm not paying till you send me the link",
        "I won't pay till you send the link", "not gonna pay until you send me the link"]
UNCHANGED_DISPUTE = ["not paying until you prove it", "not paying until you fix the work",
                     "not paying until you refund me", "not paying until you give me a discount",
                     "not paying until you cancel the fee", "not paying until you call me?",
                     "not paying until you call me, not my debt", "not paying until you send the link and fix the work",
                     "im not paying", "I won't pay until you fix the work"]


def _d(text, **kw):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן", **kw}))


@pytest.mark.parametrize("text", CALL)
def test_call_is_conditional_promise(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and "conditional_promise" in d.tags, (d.intent, d.tags)
    assert d.secondary == (Intent.CALLBACK,) and d.promise_date is None
    assert d.escalate is not Escalation.URGENT


@pytest.mark.parametrize("text", INVOICE)
def test_invoice_is_conditional_promise(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and "conditional_promise" in d.tags, (d.intent, d.tags)
    assert d.secondary == (Intent.COPY_REQUEST,) and d.promise_date is None
    assert d.escalate is not Escalation.URGENT


@pytest.mark.parametrize("text", LINK)
def test_link_is_how_to_pay(text):
    d = _d(text)
    assert d.intent is Intent.HOW_TO_PAY and not d.secondary, (d.intent, d.secondary)
    assert d.escalate is not Escalation.URGENT


@pytest.mark.parametrize("text", CALL[:2] + INVOICE[:1])
def test_same_as_standard_form(text):
    std = _d(text.replace("im not paying", "I will not pay").replace("not paying", "I will not pay"))
    d = _d(text)
    assert (d.intent, d.secondary, d.escalate, d.stop, d.tags, d.reply) == \
        (std.intent, std.secondary, std.escalate, std.stop, std.tags, std.reply)
    assert text in (d.owner_summary or "")


@pytest.mark.parametrize("text", UNCHANGED_DISPUTE)
def test_other_demands_stay_dispute(text):
    assert _d(text).intent is Intent.DISPUTE


@pytest.mark.parametrize("text,intent", [("not paying", Intent.DISPUTE),   # מנהל 1103: היה UNKNOWN
                                         ("not paying until you stop texting me", Intent.OPT_OUT),
                                         ("no payment until you send the invoice", Intent.COPY_REQUEST)])
def test_neighbours_unchanged(text, intent):
    assert _d(text).intent is intent
