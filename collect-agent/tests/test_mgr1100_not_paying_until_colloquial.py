"""מנהל 1100 · מבקר 901 (nnnnnnnnnnnnnnnnnnnnnnnn 🟡): «not paying till next week» יצא «❓ לא זיהיתי».

«I won't pay until next week» כבר דחיית תשלום בלי מועד מחייב (1098). אותה כוונה באנגלית מדוברת — בלי נושא, «going to /
gonna», «im» בלי גרש, «won't be paying», «ain't paying», «no payment until…» — לא זוהתה: בלי השהיה ובלי «עד איזה תאריך».
עכשיו אותה קריאה. רק כלל הדחייה הורחב; תנאים שתלויים בעסק, נימוק, שאלה וסירוב נקי — כמו קודם.
"""
from dataclasses import replace

import pytest

from app.conversation import WONT_PAY_UNTIL_SELF_NOTE_1094, Escalation, Intent, State, respond
from evals.harness import build_ctx


def _ctx():
    return build_ctx({"total": 120000, "name": "דנה כהן"})


def _d(text):
    return respond(text, _ctx())


CASES = [
    "not paying till next week", "I'm not going to pay until next week", "not gonna pay until friday",
    "im not paying till payday", "not paying until the end of the month", "not paying before friday",
    "no payment until next week", "won't be paying until next week", "I ain't paying till friday",
    "we're not going to pay until next month", "won't pay till friday please", "We will not be paying until payday",
    "I'm not going to pay until friday",                    # נעל «לא זיהיתי» ב-test_mgr1096 — הועבר לכאן
]


@pytest.mark.parametrize("text", CASES)
def test_deferral_without_binding_date(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and d.promise_date is None, (d.intent, d.promise_date)
    assert d.escalate is not Escalation.URGENT and d.pause_until is not None and not d.secondary and not d.plan
    assert "promise_over_limit" not in d.tags
    assert WONT_PAY_UNTIL_SELF_NOTE_1094 in d.owner_summary and text in d.owner_summary
    assert "I will pay after" not in d.owner_summary        # הקריאה הקנונית לא דולפת לכרטיס
    assert "עד איזה תאריך" in d.reply


@pytest.mark.parametrize(("text", "ref"), [
    ("not paying till next week", "I won't pay until next week"),
    ("not gonna pay until friday", "I won't pay until friday"),
    ("im not paying till payday", "I won't pay until payday"),
])
def test_same_reading_as_standard_phrasing(text, ref):
    a, b = _d(text), _d(ref)
    def key(d):
        return (d.intent, d.promise_date, d.pause_until, d.reply, d.tags, d.escalate)
    assert key(a) == key(b)


# לא חל: שאלה, נימוק, «a cent», סירוב בלי מועד, תנאי שתלוי בעסק — ללא שינוי מלפני 1100
@pytest.mark.parametrize(("text", "intent"), [
    ("not paying till next week?", Intent.UNKNOWN),
    ("not paying a cent until next week", Intent.UNKNOWN),
    ("not paying until next week because the work was not done", Intent.UNKNOWN),
    ("not paying", Intent.DISPUTE), ("not gonna pay", Intent.DISPUTE), ("no payment", Intent.UNKNOWN),
    ("im not paying", Intent.DISPUTE), ("not paying till next week, not my debt", Intent.DISPUTE),
    ("not paying until you prove it", Intent.DISPUTE), ("not paying until hell freezes over", Intent.DISPUTE),
])
def test_unchanged(text, intent):
    d = _d(text)
    assert d.intent is intent and d.pause_until is None
    assert WONT_PAY_UNTIL_SELF_NOTE_1094 not in (d.owner_summary or "")


def test_opted_out_customer_unchanged():
    ctx = replace(_ctx(), state=State.OPTED_OUT)
    d = respond("not paying till next week", ctx)
    assert d.intent is not Intent.PROMISE and WONT_PAY_UNTIL_SELF_NOTE_1094 not in (d.owner_summary or "")
