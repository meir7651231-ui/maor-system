"""מנהל 1096 (שארית 1094 ב): «אני לא משלם עד ה-15» / «אנחנו לא נשלם עד סוף החודש» / «I'm not paying until friday».

«לא אשלם עד ה-15» כבר דחיית תשלום (1094). אותו משפט בהווה / ברבים יצא «❓ לא זיהיתי» — עלה לבעל העסק בלי השהיה,
והתזכורות המשיכו. עכשיו אותה קריאה כמו 1094: הבטחה בלי מועד מחייב + השהיה קצרה + הערה בכרטיס.
"""
import pytest

from app.conversation import WONT_PAY_UNTIL_SELF_NOTE_1094, Escalation, Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", [
    "אני לא משלם עד ה-15", "אני לא משלם עד מחר", "אנחנו לא נשלם עד סוף החודש", "לא משלם עד סוף החודש",
    "לא נשלם לפני המשכורת", "אנחנו לא משלמים עד שתיכנס המשכורת", "היי, אני לא משלם עד ה-15.",
    "I'm not paying until friday", "I'm not paying before Friday", "we're not paying until payday",
    "I am not paying until the 10th",
])
def test_present_tense_refusal_until_own_date_is_deferral(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and "conditional_promise" not in d.tags, (d.intent, d.tags)
    assert d.escalate is not Escalation.URGENT and not d.secondary
    assert d.pause_until is not None and d.promise_date is None   # מושהה, בלי מועד מחייב
    assert WONT_PAY_UNTIL_SELF_NOTE_1094 in d.owner_summary and text[:40] in d.owner_summary
    assert "לא זיהיתי" not in d.owner_summary and "אשלם רק אחרי" not in d.owner_summary


@pytest.mark.parametrize("present,future", [
    ("אני לא משלם עד ה-15", "לא אשלם עד ה-15"),
    ("אנחנו לא נשלם עד סוף החודש", "לא אשלם עד סוף החודש"),
    ("I'm not paying until friday", "I won't pay until friday"),
])
def test_same_reading_as_1094(present, future):
    a, b = _d(present), _d(future)
    assert (a.intent, a.promise_date, a.pause_until, a.reply, a.escalate) == \
        (b.intent, b.promise_date, b.pause_until, b.reply, b.escalate)


# לא חל: בלי «עד / לפני», שאלה, תאריך סופי בקריאה החיובית, ניסוח שאינו ברשימה, תנאי שתלוי בעסק
@pytest.mark.parametrize("text,intent", [
    ("אני לא משלם מחר", Intent.UNKNOWN),
    ("אני לא משלם עד סוף החודש?", Intent.UNKNOWN),
    ("אני לא משלם עד סוף השבוע", Intent.UNKNOWN),
    ("I'm not paying until the end of the month", Intent.UNKNOWN),
    ("I'm not going to pay until friday", Intent.UNKNOWN),
    ("אני לא משלם עד שאקבל הסבר", Intent.DISPUTE),
    ("אני לא משלם שקל עד מחר", Intent.DISPUTE),
    ("אני לא משלם", Intent.DISPUTE),
])
def test_not_applied(text, intent):
    d = _d(text)
    assert d.intent is intent and WONT_PAY_UNTIL_SELF_NOTE_1094 not in (d.owner_summary or "")


def test_opted_out_customer_unchanged():
    from dataclasses import replace

    from app.conversation import State
    ctx = replace(build_ctx({"total": 120000, "name": "דנה כהן"}), state=State.OPTED_OUT)
    d = respond("אני לא משלם עד ה-15", ctx)
    assert d.intent is not Intent.PROMISE and WONT_PAY_UNTIL_SELF_NOTE_1094 not in (d.owner_summary or "")
