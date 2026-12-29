"""מנהל 1110 (מבקר 909 · vvvvvvvvvvvvvvvvvvvvvvvv 🔴): סירוב חשוף + «כבר שילמתי» ⇒ טענת-תשלום, לא מחלוקת — בכל סדר.

לפני: «לא אשלם, כבר שילמתי» / «I won't pay, I already paid» / «כבר שילמתי, לא אשלם שוב» ⇒ «🔴 חולק/ת על החוב», דחוף,
בעוד «לא משלם שוב, כבר שילמתי» ⇒ טענת-תשלום (תלוי-סדר). אחרי: אותה החלטה כמו טענת-התשלום לבדה — PAID_CLAIM, השהיה
«עד שתבדקו», Escalation.NORMAL — והכרטיס מצטט את כל ההודעה. רק כשהשאר לבדו טענת-תשלום נקייה.
"""
import pytest

from app.conversation import Escalation, Intent, Stop, respond
from evals.harness import build_ctx

PAID = [
    ("לא אשלם, כבר שילמתי", "כבר שילמתי"),
    ("I won't pay, I already paid", "I already paid"),
    ("I'm not paying again, I already paid", "I already paid"),
    ("כבר שילמתי, לא אשלם שוב", "כבר שילמתי"),
    ("I won't pay, I already paid in cash", "I already paid in cash"),
    ("I already paid, I won't pay", "I already paid"),
    ("I already paid. I'm not paying twice", "I already paid"),
    ("לא אשלם פעמיים, שילמתי אתמול", "שילמתי אתמול"),
    ("אני לא אשלם שוב כי כבר שילמתי", "כבר שילמתי"),
    ("I won't pay because I already paid", "I already paid"),
    ("I already paid so I'm not paying again", "I already paid"),
    ("כבר שילמתי ולא אשלם שוב", "כבר שילמתי"),
    ("I refuse to pay, I already paid", "I already paid"),
    ("we won't pay again, we paid last week", "we paid last week"),
    ("I won't pay. I already paid!", "I already paid!"),
]
UNCHANGED = [
    ("לא אשלם", Intent.DISPUTE),
    ("I won't pay", Intent.DISPUTE),
    ("לא אשלם פעמיים", Intent.DISPUTE),
    ("I won't pay twice for the same thing", Intent.DISPUTE),
    ("I won't pay, I already paid half", Intent.DISPUTE),
    ("לא אשלם, שילמתי חצי", Intent.DISPUTE),
    ("I won't pay, I already paid and the invoice is wrong", Intent.DISPUTE),
    ("I won't pay, you charged me twice", Intent.DISPUTE),
    ("I already paid, I won't pay the late fee", Intent.DISPUTE),
    ("I won't pay, did you get my payment?", Intent.DISPUTE),
    ("I won't pay, I already paid, stop texting me", Intent.OPT_OUT),
    ("I won't pay. I already paid. This is harassment", Intent.LEGAL),
    ("לא משלם שוב, כבר שילמתי", Intent.PAID_CLAIM),
    ("I already paid, not paying again", Intent.PAID_CLAIM),
    ("כבר שילמתי", Intent.PAID_CLAIM),
]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text,rest", PAID)
def test_same_decision_as_the_claim_alone(text, rest):
    d, alone = _d(text), _d(rest)
    assert d.intent is Intent.PAID_CLAIM and not d.secondary, (d.intent, d.secondary)
    assert d.stop is Stop.PAUSE and d.escalate is Escalation.NORMAL and d.auto_send is False
    assert (d.stop, d.escalate, d.tags) == (alone.stop, alone.escalate, alone.tags)
    assert d.owner_actions == alone.owner_actions
    assert "טוען/ת ששילם/ה" in d.owner_summary and "חולק/ת" not in d.owner_summary
    assert text[:40] in d.owner_summary            # הכרטיס מצטט את כל ההודעה, לא רק את טענת-התשלום


@pytest.mark.parametrize("text,intent", UNCHANGED)
def test_unchanged(text, intent):
    assert _d(text).intent is intent

