"""מנהל 1109 (מבקר 908 · uuuuuuuuuuuuuuuuuuuuuuuu 🔴): דחיית-אונליין + «כבר שילמתי» ⇒ טענת-תשלום, לא מחלוקת.

לפני: «לא אשלם באינטרנט, כבר שילמתי במזומן» / «I won't pay online, I already paid in cash» ⇒ «🔴 חולק/ת על החוב»,
דחוף, ובעל העסק לא התבקש לבדוק תשלום. אחרי: אותה החלטה כמו «כבר שילמתי במזומן» לבדה — PAID_CLAIM, השהיה «עד
שתבדקו», Escalation.NORMAL — והכרטיס מצטט את כל ההודעה. רק כשהשאר לבדו טענת-תשלום נקייה.
"""
import pytest

from app.conversation import Escalation, Intent, Stop, respond
from evals.harness import build_ctx

PAID = [
    ("לא אשלם באינטרנט, כבר שילמתי במזומן", "כבר שילמתי במזומן"),
    ("I won't pay online, I already paid in cash", "I already paid in cash"),
    ("לא אשלם בקישור, כבר העברתי", "כבר העברתי"),
    ("I won't pay online, I paid by bank transfer yesterday", "I paid by bank transfer yesterday"),
    ("I won't pay online. I already paid!", "I already paid!"),
    ("אני לא משלם בקישורים אבל שילמתי אתמול", "שילמתי אתמול"),
]
UNCHANGED = [
    ("I won't pay online, you charged me twice", Intent.DISPUTE),
    ("I won't pay online, I already paid and the invoice is wrong", Intent.DISPUTE),
    ("I won't pay online, I already paid half", Intent.DISPUTE),
    ("I won't pay online, I don't owe you anything", Intent.DISPUTE),
    ("I won't pay online, did you get my payment?", Intent.DISPUTE),
    ("I won't pay, I already paid in cash", Intent.PAID_CLAIM),       # מנהל 1110 (מבקר 909): סירוב חשוף + «שילמתי»
    ("I won't pay online, I already paid, stop texting me", Intent.OPT_OUT),
    ("I won't pay online", Intent.HOW_TO_PAY),
    ("כבר שילמתי במזומן", Intent.PAID_CLAIM),
    ("not paying online, already paid", Intent.PAID_CLAIM),
]


def _d(text, **kw):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן", **kw}))


@pytest.mark.parametrize("text,rest", PAID)
def test_same_decision_as_the_claim_alone(text, rest):
    d, alone = _d(text), _d(rest)
    assert d.intent is Intent.PAID_CLAIM and not d.secondary, (d.intent, d.secondary)
    assert d.stop is Stop.PAUSE and d.escalate is Escalation.NORMAL and d.auto_send is False
    assert (d.stop, d.escalate, d.tags) == (alone.stop, alone.escalate, alone.tags)
    assert d.owner_actions == alone.owner_actions
    assert "טוען/ת ששילם/ה" in d.owner_summary and "חולק/ת" not in d.owner_summary
    assert text[:40] in d.owner_summary            # הכרטיס מצטט את כל ההודעה, לא רק את הסיפא


@pytest.mark.parametrize("text,intent", UNCHANGED)
def test_unchanged(text, intent):
    assert _d(text).intent is intent

