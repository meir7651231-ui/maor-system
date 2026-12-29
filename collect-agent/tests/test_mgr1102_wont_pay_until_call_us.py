"""מנהל 1102 · שארית 1101 (א) + (ב): «we won't pay until you call us» / «ain't paying until you send the invoice».

לפני התיקון: (א) «we won't pay until you call us» ⇒ «🔴 חולק/ת על החוב» + דחוף, «we won't be paying until you call us»
⇒ «❓ לא זיהיתי» — «call us» לא נקרא כבקשת שיחה, אז 1092 (שדורש כוונה משנית) לא חל; (ב) «ain't paying until you send
the invoice» / «won't be paying until you call me» ⇒ בקשת העתק / שיחה בלבד, בלי ההבטחה המותנית.
עכשיו: אותה קריאה כמו «I will not pay until you call me / send the invoice». צר: דרישות אחרות / שאלה / תוספת /
«no payment until…» ⇒ ללא שינוי.
"""
import pytest

from app.conversation import Escalation, Intent, respond
from evals.harness import build_ctx

CALL_US = ["we won't pay until you call us", "we won't be paying until you call us", "I won't pay until you call us",
           "we're not paying until you call us", "not paying until you call us",
           "we ain't paying until you call us back", "We will not pay until you call us please"]
INVOICE_US = ["we won't pay until you send us the invoice", "not paying until you send us the invoice"]
AINT_CALL = ["ain't paying until you call me", "won't be paying until you call me", "aint paying till you call me"]
AINT_INVOICE = ["ain't paying until you send the invoice", "aint paying until you send the invoice",
                "I ain't paying until you send the invoice", "won't be paying until you send me the invoice"]
UNCHANGED = [("we won't pay until you call us, not our debt", Intent.DISPUTE),
             ("we won't pay until you refund us", Intent.DISPUTE),
             ("we won't pay until you leave us alone", Intent.DISPUTE),
             ("we won't pay until you fix the work", Intent.DISPUTE),
             ("we won't pay until you stop texting us", Intent.OPT_OUT),
             ("ain't paying until you call me?", Intent.CALLBACK),
             ("ain't paying until you fix the work", Intent.UNKNOWN),
             ("ain't paying until you prove it", Intent.UNKNOWN),
             ("ain't paying till you send the link", Intent.HOW_TO_PAY),
             ("no payment until you send the invoice", Intent.COPY_REQUEST),
             ("no payment until you call me", Intent.CALLBACK),
             ("ain't paying", Intent.DISPUTE),   # מנהל 1103 (מבקר 903): היה UNKNOWN
             ("I ain't paying", Intent.DISPUTE),
             ("call us", Intent.UNKNOWN)]


def _d(text, **kw):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן", **kw}))


@pytest.mark.parametrize("text", CALL_US + AINT_CALL)
def test_call_is_conditional_promise(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and "conditional_promise" in d.tags, (d.intent, d.tags)
    assert d.secondary == (Intent.CALLBACK,) and d.promise_date is None
    assert d.escalate is not Escalation.URGENT


@pytest.mark.parametrize("text", INVOICE_US + AINT_INVOICE)
def test_invoice_is_conditional_promise(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and "conditional_promise" in d.tags, (d.intent, d.tags)
    assert d.secondary == (Intent.COPY_REQUEST,) and d.promise_date is None
    assert d.escalate is not Escalation.URGENT


@pytest.mark.parametrize("text,std", [(CALL_US[0], "I will not pay until you call me"),
                                      (CALL_US[1], "I will not pay until you call me"),
                                      (AINT_CALL[0], "I will not pay until you call me"),
                                      (AINT_INVOICE[0], "I will not pay until you send the invoice")])
def test_same_as_standard_form(text, std):
    s, d = _d(std), _d(text)
    assert (d.intent, d.secondary, d.escalate, d.stop, d.tags, d.reply) == \
        (s.intent, s.secondary, s.escalate, s.stop, s.tags, s.reply)
    assert text in (d.owner_summary or "") and std not in (d.owner_summary or "")


@pytest.mark.parametrize("text,intent", UNCHANGED)
def test_neighbours_unchanged(text, intent):
    assert _d(text).intent is intent


def test_opted_out_customer_is_not_a_promise():
    from app.conversation import State
    assert _d("we won't pay until you call us", state=State.OPTED_OUT).intent is not Intent.PROMISE
